# Evaluation du reranker (indicative)

10 questions filtrees par LLM (qwen2.5:7b) ; bonne page dans les 20 candidats : 9/10.

| Configuration | nDCG@5 | MRR@10 |
|---|---|---|
| Sans reranker | 0.390 | 0.323 |
| Reranker initial | 0.789 | 0.750 |

Limites : tres petit echantillon, questions generees a partir des passages,
filtrage automatique, pertinence jugee a la page, reranker adapte non realise.
