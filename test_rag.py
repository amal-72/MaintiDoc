from rag.chain import answer

for q in ["What is scaled dot-product attention?",
          "Qu'est-ce que l'attention multi-tetes ?",
          "What BLEU score does the Transformer reach on English-to-German?",
          "Quelle est la capitale de la France ?"]:
    print("\n=== ", q)
    text, pages = answer(q)
    print(text)
    print("Pages consultees :", pages)
