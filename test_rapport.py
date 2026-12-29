import json, re
from access import set_role
from agent.agent import ask, REFUSAL

cat = json.load(open("catalogue.json", encoding="utf-8-sig"))
cases = [
    ("technicien", "How to prime the pump before start-up?", "pompe"),
    ("technicien", "Comment amorcer la pompe avant le démarrage ?", "pompe"),
    ("technicien", "How often should motor bearings be lubricated?", "moteur"),
    ("technicien", "How to check motor insulation resistance?", "moteur"),
    ("technicien", "What is the recipe for pizza?", "refus"),
    ("technicien", "slip ring brush holder maintenance", "moteur"),
    ("chef_maintenance", "slip ring brush holder maintenance", "moteur"),
    ("visiteur", "How to prime the pump before start-up?", "refus"),
]
out = ["# Tests documentaires et d'accès", ""]
for i, (role, q, expected) in enumerate(cases, 1):
    set_role(role)
    text = ask(q, thread_id=f"test{i}")[0]
    docs = re.findall(r"([\w.-]+\.pdf) p\.\d+", text)
    if expected == "refus":
        ok = text.startswith(REFUSAL[:25])
    else:
        ok = bool(docs) and all(cat[d]["famille"] == expected and
                                role in cat[d]["roles_autorises"] for d in docs)
    print(i, role, q, "->", "OK" if ok else "ECHEC", flush=True)
    out += [f"## Test {i} : {'OK' if ok else 'ECHEC'}",
            f"- Rôle : {role}", f"- Question : {q}",
            f"- Attendu : {expected}", "", text, ""]
open("rapport_tests.md", "w", encoding="utf-8").write("\n".join(out))
