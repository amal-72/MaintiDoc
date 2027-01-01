import json, os, tempfile
os.environ["MAINTIDOC_TICKETS"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["MAINTIDOC_SECRET"] = "secret-de-test"
os.environ["MAINTIDOC_ROLE"] = "technicien"
from mcp_server import create_ticket, get_open_tickets, sign


def refuse(f, *args):
    try:
        f(*args)
    except ValueError:
        return True
    return False


a = ("P-101", "Fuite", "Fuite garniture")
token = "tech1:" + sign("tech1", *a)

assert refuse(create_ticket, *a, "tech1:faux")
print("OK : approbation invalide refusee")
assert refuse(create_ticket, "P-101", "Fuite", "Texte modifie", token)
print("OK : contenu modifie refuse")
assert create_ticket(*a, token) == create_ticket(*a, token)
assert len(json.loads(get_open_tickets("P-101"))) == 1
print("OK : pas de doublon")
os.environ["MAINTIDOC_ROLE"] = "visiteur"
assert refuse(get_open_tickets, "P-101")
print("OK : visiteur refuse")
