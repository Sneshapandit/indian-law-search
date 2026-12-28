import streamlit as st

from lawsearch.data import ACTS, REPLACED_BY, load_sections
from lawsearch.search import Embedder, LawSearch, Reranker, load_vectors

MIN_SIMILARITY = 0.573
METHODS = {"Best match": "reranked", "Meaning": "semantic", "Keywords": "keyword", "Meaning and keywords": "hybrid"}
EXAMPLES = [
    "The bank returned my cheque because there was not enough money",
    "How long can the police hold me before taking me to a judge?",
    "Fine for not giving way to an ambulance",
    "section 420 IPC",
]

st.set_page_config(page_title="Indian Law Search", page_icon="⚖️", layout="centered")


@st.cache_resource(show_spinner="Loading the Acts and the search model...")
def load_engine():
    return LawSearch(load_sections(), embedder=Embedder(), vectors=load_vectors(), reranker=Reranker())


def use_example(question):
    st.session_state.question = question


def show_section(section, passage=None):
    with st.container(border=True):
        st.markdown(f"**Section {section.number}: {section.title}**")
        st.caption(ACTS[section.act])
        text = passage or section.text
        st.write(text[:450] + ("..." if len(text) > 450 else ""))
        if section.act in REPLACED_BY:
            st.caption(f"Replaced on 1 July 2024 by the {REPLACED_BY[section.act]}.")
        with st.expander("Read the full section"):
            st.write(section.text)


engine = load_engine()

st.title("Indian Law Search")
st.write(f"Describe a situation in everyday words and find the matching sections across {len(ACTS)} Indian Acts.")

question = st.text_input("Your question", key="question", placeholder="Describe what happened in a full sentence")
columns = st.columns(2)
for position, example in enumerate(EXAMPLES):
    columns[position % 2].button(example, on_click=use_example, args=(example,), use_container_width=True)

with st.sidebar:
    st.header("Options")
    method = METHODS[st.radio("Search by", list(METHODS))]
    top_k = st.slider("Number of results", 3, 10, 5)
    acts = st.multiselect("Acts", list(ACTS), format_func=ACTS.get, placeholder="All Acts")
    st.caption(f"{len(engine.sections):,} sections searched")

if question.strip():
    exact = engine.lookup(question, acts)
    if exact:
        for section in exact:
            show_section(section)
    elif engine.closest_match(question) < MIN_SIMILARITY:
        st.warning("No section looks close to this question. Try describing the legal problem.")
    else:
        results = engine.search(question, method, top_k, acts)
        if not results:
            st.warning("No matching sections. Try different words or another search method.")
        for result in results:
            show_section(result.section, result.passage)

st.divider()
st.caption(
    "A search tool for learning, not legal advice. The text was collected in 2021 and may not include later "
    "amendments. Check [India Code](https://www.indiacode.nic.in) for the current law."
)
