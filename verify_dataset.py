import json, os, re

C, V = "dataset/candidats.jsonl", "dataset/verifies.jsonl"
load = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []
done = {r["id"]: r["ok"] for r in load(V)}
n = sum(done.values())

for r in load(C):
    if r["id"] in done or re.search(r"Tel:|Fax|contact|address|adresse", r["passage"] + r["question"], re.I):
        continue
    print("\n" + "-" * 60)
    print(r["passage"][:900])
    print("\nQUESTION :", r["question"])
    k = ""
    while k not in ("o", "n", "q"):
        k = input(f"[{n}/800] bonne ? o=oui n=non q=quitter : ").lower()
    if k == "q":
        break
    r["ok"] = k == "o"
    n += r["ok"]
    with open(V, "a", encoding="utf-8") as f:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
