from retrieval.search import retrieve

for q in ["What is scaled dot-product attention?",
          "Qu'est-ce que l'attention multi-tetes ?",
          "What BLEU score does the Transformer reach on English-to-German?"]:
    print("\n=== ", q)
    for r in retrieve(q):
        print(f"[p.{r['page']}] score={r['score']}  {r['text'][:150]!r}")
