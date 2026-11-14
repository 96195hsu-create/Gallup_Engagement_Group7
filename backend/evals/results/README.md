# backend/evals/results

Results of the evaluation runs (Evaluation v5.1, sections 0.7 and 5.1). Synthetic demo data only; no key, no real names.

| file | what it is |
| --- | --- |
| `run_log.csv` | One row per test session: who ran what, on which version, and the result (Evaluation v5.1, section 0.7) |
| `rag_retrieval.csv` | Output of `evals/rag_retrieval.py`: passages per item, fallback use and passage ids (no Gallup text); each run replaces it |
| `rag_m10_judge.csv` | Output of `evals/rag_judge.py`: the judge's label per passage and the rows a person checks (no Gallup text) |
