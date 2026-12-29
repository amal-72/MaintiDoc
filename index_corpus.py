import glob, json, os
from store import payloads
from ingestion.pipeline import _purge
from ingestion.index_text import index_text

with open("catalogue.json", encoding="utf-8-sig") as f:
    cat = json.load(f)
files = sorted(glob.glob("data/corpus/*/*.pdf"))
for path in files:
    name = os.path.basename(path)
    if name not in cat:
        stem = name[:-4]
        cat[name] = {"doc_id": stem, "titre": stem,
                     "famille": "pompe" if "pompes" in path else "moteur",
                     "version": "a relever", "actif": True,
                     "roles_autorises": ["technicien", "chef_maintenance"]}
with open("catalogue.json", "w", encoding="utf-8") as f:
    json.dump(cat, f, indent=2)

done = {p["source"] for p in payloads("chunks")}
todo = [p for p in files if os.path.basename(p) not in done]
for i, path in enumerate(todo, 1):
    print(f"==> {i}/{len(todo)} {path}", flush=True)
    _purge(os.path.basename(path))
    print("pages, tableaux :", index_text(path), flush=True)
print(len({p["source"] for p in payloads("chunks")}), "documents indexes")
