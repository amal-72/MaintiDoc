from access import set_role
from retrieval.search import retrieve, search_figures

for role in [None, "visiteur", "technicien"]:
    set_role(role)
    q = "multi-head attention"
    print(role, len(retrieve(q)), len(search_figures(q)))
