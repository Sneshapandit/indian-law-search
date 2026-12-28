import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from lawsearch.data import ACTS, Section

INDEX_FILE = Path(__file__).resolve().parent.parent / "index" / "embeddings.npz"
MODEL_NAME = "BAAI/bge-small-en-v1.5"
RERANKER_NAME = "Xenova/ms-marco-MiniLM-L-6-v2"
CHUNK_WORDS = 180
CHUNK_OVERLAP = 40
RRF_K = 60
CANDIDATES = 50
RERANK_CANDIDATES = {"semantic": 25, "keyword": 10}

STOPWORDS = set(
    "a an and any are as at be been by can do does for from has have he her his how i if in is it its me my "
    "of on or she shall should such that the their them there they this to was what when where which who will "
    "with would you your someone somebody".split()
)

ACT_NAMES = {
    "ipc": "IPC", "indian penal code": "IPC", "penal code": "IPC",
    "crpc": "CRPC", "cr.p.c": "CRPC", "code of criminal procedure": "CRPC",
    "evidence act": "IEA", "iea": "IEA",
    "cpc": "CPC", "code of civil procedure": "CPC",
    "ni act": "NIA", "negotiable instruments act": "NIA", "nia": "NIA",
    "hindu marriage act": "HMA", "hma": "HMA",
    "divorce act": "IDA", "ida": "IDA",
    "motor vehicles act": "MVA", "mv act": "MVA", "mva": "MVA",
}
SECTION_NUMBER = re.compile(r"\b(?:section|sec\.?|s\.)\s*(\d+[a-z]{0,2})\b", re.IGNORECASE)


@dataclass
class Result:
    section: Section
    score: float
    passage: str


def stem(word):
    for ending in ("ingly", "edly", "ing", "ied", "ies", "ed", "es", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[: -len(ending)] + ("y" if ending in ("ied", "ies") else "")
    return word


def tokenize(text):
    return [stem(word) for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in STOPWORDS]


def split_text(text, size=CHUNK_WORDS, overlap=CHUNK_OVERLAP):
    words = text.split()
    chunks = []
    for start in range(0, max(len(words), 1), size - overlap):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


def find_section_number(query):
    """Return (act or None, section number) when the query names a section, such as "section 420 IPC"."""
    lowered = query.lower()
    act = next(
        (ACT_NAMES[name] for name in sorted(ACT_NAMES, key=len, reverse=True)
         if re.search(rf"\b{re.escape(name)}\b", lowered)),
        None,
    )
    match = SECTION_NUMBER.search(query)
    if match:
        return act, match.group(1).upper()
    if act:
        number = re.fullmatch(r"\D*?\b(\d+[a-z]{0,2})\b\D*", lowered)
        if number and len(lowered.split()) <= 6:
            return act, number.group(1).upper()
    return None


class Embedder:
    def __init__(self, model_name=MODEL_NAME):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(model_name)

    def passages(self, texts):
        return np.array(list(self.model.passage_embed(texts)), dtype="float32")

    def query(self, text):
        return np.array(next(iter(self.model.query_embed(text))), dtype="float32")


class Reranker:
    def __init__(self, model_name=RERANKER_NAME):
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self.model = TextCrossEncoder(model_name)

    def scores(self, query, texts):
        return list(self.model.rerank(query, texts))


class LawSearch:
    def __init__(self, sections, embedder=None, vectors=None, reranker=None):
        self.sections = sections
        self.embedder = embedder
        self.reranker = reranker
        self.chunks = []
        self.owner = []
        for position, section in enumerate(sections):
            for chunk in split_text(section.text):
                self.chunks.append(chunk)
                self.owner.append(position)
        self.owner = np.array(self.owner)
        self.bm25 = BM25Okapi([tokenize(self.passage(i)) for i in range(len(self.chunks))])
        self.vectors = vectors
        if vectors is None and embedder is not None:
            self.vectors = embedder.passages([self.passage(i) for i in range(len(self.chunks))])
        if self.vectors is not None and len(self.vectors) != len(self.chunks):
            raise ValueError("The saved index does not match the sections. Run python -m lawsearch.build_index.")

    def passage(self, index):
        section = self.sections[self.owner[index]]
        return f"{ACTS[section.act]}. {section.title}. {self.chunks[index]}"

    def _best_per_section(self, chunk_scores, allowed):
        """Score each section by its best chunk."""
        best = {}
        for index in np.argsort(-chunk_scores, kind="stable"):
            position = int(self.owner[index])
            if position in best or self.sections[position].act not in allowed:
                continue
            if chunk_scores[index] <= 0:
                break
            best[position] = (float(chunk_scores[index]), int(index))
            if len(best) == CANDIDATES:
                break
        return best

    def keyword_scores(self, query):
        return self.bm25.get_scores(tokenize(query))

    def semantic_scores(self, query):
        return self.vectors @ self.embedder.query(query)

    def search(self, query, method="hybrid", top_k=5, acts=None):
        query = query.strip()
        allowed = set(acts or ACTS)
        if not query:
            return []

        if method == "reranked":
            return self._reranked(query, allowed, top_k)

        rankings = []
        if method in ("keyword", "hybrid"):
            rankings.append(self._best_per_section(self.keyword_scores(query), allowed))
        if method in ("semantic", "hybrid"):
            rankings.append(self._best_per_section(self.semantic_scores(query), allowed))

        if len(rankings) == 1:
            combined = {position: score for position, (score, _) in rankings[0].items()}
        else:
            combined = {}
            for ranking in rankings:
                for rank, position in enumerate(ranking, start=1):
                    combined[position] = combined.get(position, 0) + 1 / (RRF_K + rank)

        order = sorted(combined, key=lambda position: -combined[position])[:top_k]
        results = []
        for position in order:
            index = next(ranking[position][1] for ranking in reversed(rankings) if position in ranking)
            results.append(Result(self.sections[position], combined[position], self.chunks[index]))
        return results

    def _reranked(self, query, allowed, top_k):
        """Collect candidates from both searches, then score each one against the question."""
        candidates = {}
        for name, scores in (("semantic", self.semantic_scores(query)), ("keyword", self.keyword_scores(query))):
            ranking = self._best_per_section(scores, allowed)
            for position in list(ranking)[: RERANK_CANDIDATES[name]]:
                candidates.setdefault(position, ranking[position][1])
        if not candidates:
            return []
        scores = self.reranker.scores(query, [self.passage(index) for index in candidates.values()])
        scored = sorted(zip(scores, candidates.items()), key=lambda item: -item[0])[:top_k]
        return [Result(self.sections[position], float(score), self.chunks[index])
                for score, (position, index) in scored]

    def lookup(self, query, acts=None):
        """Find sections by number, for queries such as "section 420 IPC"."""
        found = find_section_number(query)
        if not found:
            return []
        act, number = found
        allowed = {act} if act else set(acts or ACTS)
        return [s for s in self.sections if s.act in allowed and s.number.upper() == number]

    def closest_match(self, query):
        """Highest similarity between the question and any passage, from -1 to 1."""
        return float(self.semantic_scores(query).max())


def save_vectors(vectors, path=INDEX_FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, vectors=vectors.astype("float16"))


def load_vectors(path=INDEX_FILE):
    if not path.exists():
        return None
    vectors = np.load(path)["vectors"].astype("float32")
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
