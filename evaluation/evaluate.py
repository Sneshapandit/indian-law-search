"""Score each search method on questions with known correct sections."""
import csv
from pathlib import Path

from lawsearch.data import load_sections
from lawsearch.search import Embedder, LawSearch, Reranker, load_vectors

FOLDER = Path(__file__).resolve().parent
METHODS = ("keyword", "semantic", "hybrid", "reranked")
TOP_K = 10


def load_questions(path=FOLDER / "questions.csv"):
    with open(path, encoding="utf-8", newline="") as file:
        return [
            {"split": row["split"], "question": row["question"], "sections": set(row["sections"].split())}
            for row in csv.DictReader(file)
        ]


def first_correct_rank(found, correct):
    return next((rank for rank, section_id in enumerate(found, start=1) if section_id in correct), None)


def summarise(ranks):
    count = len(ranks)
    return {
        "top_1": sum(rank == 1 for rank in ranks) / count,
        "top_5": sum(rank is not None and rank <= 5 for rank in ranks) / count,
        "mrr": sum(1 / rank for rank in ranks if rank) / count,
    }


def best_threshold(relevant, unrelated):
    """Midpoint between the groups if they separate, otherwise the value with fewest mistakes."""
    candidates = sorted(relevant + unrelated)
    midpoints = [(a + b) / 2 for a, b in zip(candidates, candidates[1:])]
    return min(
        midpoints,
        key=lambda t: (sum(s < t for s in relevant) + sum(s >= t for s in unrelated),
                       abs(t - (min(relevant) + max(unrelated)) / 2)),
    )


def main():
    engine = LawSearch(load_sections(), embedder=Embedder(), vectors=load_vectors(), reranker=Reranker())
    questions = load_questions()
    lines = ["# Results", ""]
    misses = []
    best = None

    for split, label in (("dev", "Development questions"), ("test", "Test questions")):
        rows = [q for q in questions if q["split"] == split and q["sections"]]
        lines += [f"## {label} ({len(rows)})", "",
                  "| Method | Correct section first | Correct section in top 5 | MRR@10 |", "|---|---|---|---|"]
        scores = {}
        for method in METHODS:
            ranks = []
            for row in rows:
                found = [r.section.id for r in engine.search(row["question"], method, TOP_K)]
                rank = first_correct_rank(found, row["sections"])
                ranks.append(rank)
                if split == "test" and method == best and (rank is None or rank > 5):
                    misses.append((row["question"], sorted(row["sections"]), found[:3]))
            score = scores[method] = summarise(ranks)
            lines.append(f"| {method.capitalize()} | {score['top_1']:.1%} | {score['top_5']:.1%} | {score['mrr']:.3f} |")
        lines.append("")
        if split == "dev":
            best = max(METHODS, key=lambda name: scores[name]["mrr"])
            lines += [f"Best on the development questions: **{best}**", ""]

    closeness = {
        (split, related): [engine.closest_match(q["question"]) for q in questions
                           if q["split"] == split and bool(q["sections"]) == related]
        for split in ("dev", "test") for related in (True, False)
    }
    threshold = best_threshold(closeness["dev", True], closeness["dev", False])
    kept = sum(s >= threshold for s in closeness["test", True])
    refused = sum(s < threshold for s in closeness["test", False])
    lines += ["## Turning away unrelated questions", "",
              f"Similarity cut-off chosen on the development questions: {threshold:.3f}", "",
              f"- Unrelated test questions turned away: {refused} of {len(closeness['test', False])}",
              f"- Legal test questions still answered: {kept} of {len(closeness['test', True])}", "",
              f"## Test questions where {best} search missed the top 5", "",
              "| Question | Correct | Top 3 found |", "|---|---|---|"]
    lines += [f"| {q} | {', '.join(c)} | {', '.join(f)} |" for q, c, f in misses] or ["| None | | |"]

    report = "\n".join(lines) + "\n"
    (FOLDER / "results.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
