# backend/evals

Evaluation inputs and results for the team's evaluation document (EnvolAI Evaluation v5.1). The app never reads this folder.

| file | what it is |
| --- | --- |
| `rag_retrieval.py` | RAG retrieval check, section 3.5 (M-08, M-09, and the M-10 relevance sheet); code only, no model call |
| `rag_judge.py` | M-10 relevance labelled by an LLM judge with a fixed rubric, then checked by one person on 20 % of the rows |
| `scores/` | Part 4 score sheets, one file per rater and task |
| `results/` | Results of the evaluation runs: `run_log.csv` and the other result files (Evaluation v5.1, sections 0.7 and 5.1) |
