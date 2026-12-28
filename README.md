# Indian Law Search

Describe a situation in everyday words and find the matching sections across eight Indian Acts.

**Live app:** https://indian-law-search.streamlit.app

For example, "The bank returned my cheque because there was not enough money" finds section 138 of the Negotiable Instruments Act, "Dishonour of cheque for insufficiency, etc., of funds in the account".

> **For learning, not legal advice.** The text was collected in 2021 and may miss later amendments. The app marks sections of the IPC, CrPC and Evidence Act, which were replaced on 1 July 2024.

## Results

The evaluation set has 75 legal questions, each labelled with the correct section or sections. The search method was chosen on 20 of them. These are the scores on the other 55:

| Method | Correct section first | Correct section in top 5 | MRR@10 |
|---|---|---|---|
| Keyword (BM25) | 27.3% | 50.9% | 0.361 |
| Semantic (embeddings) | 36.4% | 74.5% | 0.532 |
| Hybrid (both, merged by rank) | 38.2% | 67.3% | 0.520 |
| **Reranked** | **47.3%** | **78.2%** | **0.605** |

- Keyword search struggles because people and statutes use different words.
- Merging the two rankings put fewer correct sections in the top 5 than semantic search alone, because the weak keyword results pulled good ones down.
- Using keyword search only to suggest extra candidates, then scoring every candidate with a second model, worked best.
- All 5 unrelated test questions, such as "Cheap flights from Mumbai to Dubai", were turned away. So were 2 of the 55 legal ones.

The questions are in [`evaluation/questions.csv`](evaluation/questions.csv), and the full scores with every miss are in [`evaluation/results.md`](evaluation/results.md).

## How it works

```text
Question
  |-- names a section, such as "section 420 IPC" --> show that section
  |-- not close to any section -------------------> say so
  |-- otherwise:
        25 sections by meaning (bge-small embeddings)
      + 10 sections by keywords (BM25)
        --> scored against the question by a cross-encoder --> top results
```

1. **Data:** 1,916 sections are read from a SQLite file. Repealed and empty sections are dropped, and footnote marks are removed.
2. **Passages:** long sections are split into 180-word passages with a 40-word overlap. Each carries its Act and title.
3. **Index:** passage embeddings are saved in `index/`, so the app starts without recomputing them.
4. **Checks:** every push to `main` that changes the code runs the tests, rebuilds the index and scores all four methods again.

## Run it

```bash
git clone https://github.com/Sneshapandit/indian-law-search.git
cd indian-law-search
pip install -r requirements.txt
streamlit run app.py
```

The first run downloads the Acts and two small models. No API key is needed.

```bash
pip install pytest
python -m pytest                  # tests
python -m lawsearch.build_index   # rebuild the index
python -m evaluation.evaluate     # score the search methods
```

## Limits

- Full sentences work better than short phrases. "My cheque bounced" puts the definition of a cheque first instead of section 138.
- The test set is small and has not been checked by a lawyer, who might accept other sections as correct.
- It covers eight Acts and no court judgments.
- It finds sections. It does not explain them or apply them to a case.

## Data

The Acts come from [civictech-India/Indian-Law-Penal-Code-Json](https://github.com/civictech-India/Indian-Law-Penal-Code-Json), downloaded at a fixed version when the app starts. For the current law, use [India Code](https://www.indiacode.nic.in).
