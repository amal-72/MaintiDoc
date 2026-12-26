import re
import ollama
import config
from retrieval.search import retrieve

MIN_SCORE = 0.45   # a calibrer avec test_scores.py
REFUSAL = "Cette information ne figure pas dans le document."

SYSTEM = (
    "Tu es MaintiDoc, un assistant documentaire. Tu reponds UNIQUEMENT avec "
    "les extraits fournis. N'utilise jamais tes connaissances generales. "
    f"Si les extraits ne contiennent pas la reponse, reponds exactement : "
    f"'{REFUSAL}' et rien d'autre. "
    "Reponds en quelques phrases, dans la langue de la question."
)


def _chat(messages):
    kwargs = dict(model=config.LLM_MODEL, messages=messages,
                  options={"temperature": 0, "num_ctx": 3072, "num_predict": 300})
    if config.LLM_MODEL.startswith("qwen3"):
        kwargs["think"] = False
    resp = ollama.chat(**kwargs)
    text = resp["message"]["content"]
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def answer(question, k=3):
    passages = retrieve(question, k=k)
    if not passages or passages[0]["score"] < MIN_SCORE:
        return REFUSAL, []

    context = "\n\n".join(f"[p.{p['page']}] {p['text'][:900]}" for p in passages)
    text = _chat([
        {"role": "system", "content": SYSTEM},
        {"role": "user",
         "content": f"Extraits:\n{context}\n\nQuestion: {question}"},
    ])
    if text.startswith(REFUSAL[:25]):
        return REFUSAL, []

    pages = sorted({p["page"] for p in passages})
    sources = ", ".join(f"p.{p}" for p in pages)
    return f"{text}\n\nSources : {sources}", pages
