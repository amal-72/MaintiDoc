from access import set_role
from retrieval.search import retrieve

questions = ["How to prime the pump before start-up?",
             "How often should motor bearings be lubricated?",
             "slip ring brush holder maintenance"]

for role in ["visiteur", "technicien", "chef_maintenance"]:
    set_role(role)
    print("\n###", role)
    for q in questions:
        res = retrieve(q, k=3)
        print(q, "->", [(r["source"], r["page"], r["score"]) for r in res])
