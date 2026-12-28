import numpy as np
import pytest

from evaluation.evaluate import best_threshold, first_correct_rank, load_questions, summarise
from lawsearch.data import Section, clean_text, load_sections
from lawsearch.search import LawSearch, find_section_number, split_text


class FakeEmbedder:
    """Embeds text as counts of a few topics."""

    topics = [("cheque", "bank"), ("theft", "steal", "stole"), ("helmet", "headgear")]

    def _embed(self, text):
        vector = np.array([sum(text.lower().count(w) for w in topic) for topic in self.topics], dtype="float32")
        return vector / (np.linalg.norm(vector) or 1)

    def passages(self, texts):
        return np.array([self._embed(text) for text in texts])

    def query(self, text):
        return self._embed(text)


class FakeReranker:
    def scores(self, query, texts):
        return [sum(word in text.lower() for word in query.lower().split()) for text in texts]


SECTIONS = [
    Section("NIA", "138", "Dishonour of cheque", "A cheque returned by the bank unpaid."),
    Section("IPC", "379", "Punishment for theft", "Whoever commits theft shall be punished."),
    Section("MVA", "129", "Wearing of protective headgear", "Every person riding a motor cycle shall wear headgear."),
    Section("MVA", "138", "Power of State Government to make rules", "The State Government may make rules."),
    Section("IPC", "498A", "Cruelty by husband", "Whoever subjects such woman to cruelty shall be punished."),
]


@pytest.fixture
def engine():
    return LawSearch(SECTIONS, embedder=FakeEmbedder(), reranker=FakeReranker())


@pytest.mark.parametrize("method", ["keyword", "semantic", "hybrid", "reranked"])
def test_finds_the_matching_section(engine, method):
    assert engine.search("my cheque came back from the bank", method)[0].section.id == "NIA-138"


def test_semantic_search_matches_different_words(engine):
    assert engine.search("someone stole it", "semantic")[0].section.id == "IPC-379"
    assert engine.search("someone stole it", "keyword") == []


def test_act_filter(engine):
    found = {r.section.act for r in engine.search("punished for theft or riding", "keyword", acts=["MVA"])}
    assert found == {"MVA"}


@pytest.mark.parametrize("query, expected", [
    ("section 420 IPC", ("IPC", "420")),
    ("What does Section 498a of the Indian Penal Code say?", ("IPC", "498A")),
    ("sec 138", (None, "138")),
    ("IPC 302", ("IPC", "302")),
    ("punishment for theft", None),
    ("a gang of 5 people", None),
])
def test_section_numbers_in_questions(query, expected):
    assert find_section_number(query) == expected


def test_lookup_uses_the_act_name(engine):
    assert [s.id for s in engine.lookup("section 138 NI Act")] == ["NIA-138"]
    assert [s.id for s in engine.lookup("section 138")] == ["NIA-138", "MVA-138"]


def test_empty_question(engine):
    assert engine.search("   ") == []


def test_saved_index_must_match_the_sections():
    with pytest.raises(ValueError):
        LawSearch(SECTIONS, vectors=np.zeros((2, 3)))


def test_long_text_is_split_with_overlap():
    chunks = split_text(" ".join(str(n) for n in range(300)), size=180, overlap=40)
    assert len(chunks) == 2
    assert chunks[1].startswith("140 ")


def test_footnote_marks_are_removed():
    assert clean_text("1[(a) has alcohol] or 2*** drugs") == "(a) has alcohol or drugs"


def test_scores():
    assert first_correct_rank(["A", "B"], {"B"}) == 2
    assert first_correct_rank(["A"], {"B"}) is None
    assert summarise([1, 2, None, None]) == {"top_1": 0.25, "top_5": 0.5, "mrr": 0.375}
    assert 0.4 < best_threshold([0.6, 0.7], [0.3, 0.4]) < 0.6


def test_every_expected_section_exists():
    ids = {section.id for section in load_sections()}
    expected = {section_id for question in load_questions() for section_id in question["sections"]}
    assert expected <= ids


def test_test_questions_are_not_reused_from_development():
    questions = load_questions()
    text = [q["question"].lower() for q in questions]
    assert len(text) == len(set(text))
