import hashlib, json, os, random
import ollama
import config
from store import payloads

random.seed(42)
docs = {}
for p in payloads("chunks"):
    if p["source"] != "attention.pdf" and p.get("type") == "text" and len(p["text"]) > 400:
        docs.setdefault(p["source"], []).append(p)

names = sorted(docs)
random.shuffle(names)
split = {n: "test" if i < 6 else "val" if i < 10 else "train" for i, n in enumerate(names)}

path = "dataset/candidats.jsonl"
done = set()
if os.path.exists(path):
    done = {json.loads(l)["id"] for l in open(path, encoding="utf-8")}

sample = [p for n in sorted(docs)
          for p in random.sample(docs[n], min(35, len(docs[n])))]
for i, p in enumerate(sample):
    key = hashlib.md5((p["source"] + p["text"]).encode()).hexdigest()
    if key in done:
        continue
    lang = "French" if i % 2 else "English"
    prompt = (f"Write one short question in {lang} that a maintenance technician "
              "could ask and that this passage answers. Reply with the question only. "
              "If the passage has no useful maintenance information, reply SKIP.\n\n"
              + p["text"][:1500])
    q = ollama.chat(model=config.LLM_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    options={"temperature": 0.3, "num_predict": 60}
                    )["message"]["content"].strip()
    if "SKIP" in q or "?" not in q:
        continue
    row = {"id": key, "question": q, "passage": p["text"], "source": p["source"],
           "page": p["page"], "lang": lang, "split": split[p["source"]]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(i + 1, "/", len(sample), q, flush=True)
