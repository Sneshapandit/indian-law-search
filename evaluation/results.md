# Results

## Development questions (20)

| Method | Correct section first | Correct section in top 5 | MRR@10 |
|---|---|---|---|
| Keyword | 30.0% | 45.0% | 0.366 |
| Semantic | 55.0% | 70.0% | 0.631 |
| Hybrid | 45.0% | 65.0% | 0.530 |
| Reranked | 70.0% | 80.0% | 0.749 |

Best on the development questions: **reranked**

## Test questions (55)

| Method | Correct section first | Correct section in top 5 | MRR@10 |
|---|---|---|---|
| Keyword | 27.3% | 50.9% | 0.361 |
| Semantic | 36.4% | 74.5% | 0.532 |
| Hybrid | 38.2% | 67.3% | 0.520 |
| Reranked | 47.3% | 78.2% | 0.605 |

## Turning away unrelated questions

Similarity cut-off chosen on the development questions: 0.573

- Unrelated test questions turned away: 5 of 5
- Legal test questions still answered: 53 of 55

## Test questions where reranked search missed the top 5

| Question | Correct | Top 3 found |
|---|---|---|
| A shopkeeper tricked me into paying for goods he never meant to send | IPC-415, IPC-417, IPC-420 | IPC-487, CRPC-453, IPC-241 |
| A man secretly recorded a woman while she was changing clothes | IPC-354C | CRPC-161, CRPC-154, IPC-354D |
| A driver killed a pedestrian through carelessness | IPC-304A | MVA-184, MVA-134, IPC-279 |
| Is a person who is mentally ill responsible for a crime? | IPC-84 | CRPC-54A, IPC-305, MVA-186 |
| Which offences can be settled between the two sides? | CRPC-320 | CRPC-219, CRPC-184, CRPC-218 |
| Can the High Court cancel a false criminal case? | CRPC-482 | CRPC-396, CRPC-407, CRPC-186 |
| Reasons a Hindu wife can ask the court to end her marriage | HMA-13 | HMA-9, HMA-25, HMA-10 |
| My wife left home for no good reason and I want her to come back | HMA-9, IDA-32 | CRPC-125, IDA-24, IDA-30 |
| Christian husband and wife both agree to divorce | IDA-10A | IDA-10, IDA-52, HMA-13 |
| I let my friend drive my car but he has no licence | MVA-180, MVA-5 | MVA-6, MVA-3, MVA-7 |
| Challenge a civil court decision in a higher court | CPC-96 | CPC-115, CPC-103, CPC-98 |
| Ask the court to be told before any order is passed against me in a civil case | CPC-148A | CPC-9, CPC-136, CPC-104 |
