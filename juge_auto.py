import json, os, ollama

load = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []
human = {r["id"]: r["ok"] for r in load("dataset/verifies.jsonl")}
schema = {"type": "object", "properties": {"repond": {"type": "boolean"}, "preuve": {"type": "string"}},
          "required": ["repond", "preuve"]}
norm = lambda t: " ".join(t.lower().split())
rows = load("dataset/candidats.jsonl")

with open("dataset/juges.jsonl", "w", encoding="utf-8") as f:
    for i, r in enumerate(rows, 1):
        if r["id"] in human:
            r["ok"], r["juge"] = human[r["id"]], "humain"
        else:
            prompt = ("Does the passage explicitly answer the question? Be strict. If yes, copy "
                      "the exact sentence from the passage as 'preuve'.\n\nPASSAGE:\n"
                      + r["passage"] + "\n\nQUESTION: " + r["question"])
            out = ollama.chat(model="qwen2.5:7b", format=schema, options={"temperature": 0, "num_ctx": 4096},
                              messages=[{"role": "user", "content": prompt}])
            v = json.loads(out["message"]["content"])
            r["ok"] = v["repond"] and len(v["preuve"]) > 15 and norm(v["preuve"]) in norm(r["passage"])
            r["juge"] = "qwen2.5:7b"
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(i, "/", len(rows), "OK" if r["ok"] else "rejete")
