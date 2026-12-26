from retrieval.search import retrieve

qs = ["What is scaled dot-product attention?",
      "Qu'est-ce que l'attention multi-tetes ?",
      "What BLEU score does the Transformer reach on English-to-German?",
      "Quelle est la capitale de la France ?",
      "Comment changer un pneu de voiture ?",
      "Quelle est la recette de la pizza ?"]
for q in qs:
    r = retrieve(q, k=3)
    print(f"{r[0]['score']:.3f}  {q}")
