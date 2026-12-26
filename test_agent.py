import time
from agent.agent import ask

for q in ["What is scaled dot-product attention?",
          "Et combien de tetes (heads) utilise-t-on ?",
          "Show the multi-head attention diagram",
          "Quelle est la capitale de la France ?"]:
    t = time.time()
    text, pages, images, used = ask(q, thread_id="test")
    print("\n===", q)
    print(text)
    print("outils:", used, "| pages:", pages, "| images:", images, "|", round(time.time() - t), "s")
