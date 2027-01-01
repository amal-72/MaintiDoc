import hashlib, hmac, json, os, sqlite3
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("maintenance")
ROLES = {"technicien", "chef_maintenance"}
USERS = {"tech1", "chef1"}
HISTORY = {"P-101": ["2026-11-12 : remplacement garniture mecanique"],
           "M-201": ["2026-10-03 : graissage des roulements"]}


def check(equipment_id):
    if os.getenv("MAINTIDOC_ROLE") not in ROLES:
        raise ValueError("Acces refuse")
    if equipment_id not in HISTORY:
        raise ValueError("Equipement inconnu")


def sign(user, equipment_id, title, description):
    data = json.dumps([user, equipment_id, title, description]).encode()
    return hmac.new(os.environ["MAINTIDOC_SECRET"].encode(), data, hashlib.sha256).hexdigest()


def db():
    c = sqlite3.connect(os.getenv("MAINTIDOC_TICKETS", "tickets.db"))
    c.execute("CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, cle TEXT UNIQUE,"
              " equipment_id TEXT, title TEXT, description TEXT, user TEXT)")
    return c


@mcp.tool()
def get_equipment_history(equipment_id: str) -> str:
    check(equipment_id)
    return json.dumps(HISTORY[equipment_id])


@mcp.tool()
def get_open_tickets(equipment_id: str) -> str:
    check(equipment_id)
    rows = db().execute("SELECT id, title FROM tickets WHERE equipment_id=?", (equipment_id,))
    return json.dumps([{"id": i, "title": t} for i, t in rows])


@mcp.tool()
def create_ticket(equipment_id: str, title: str, description: str, approval_token: str) -> str:
    check(equipment_id)
    user, _, signature = approval_token.partition(":")
    expected = sign(user, equipment_id, title, description)
    if user not in USERS or not hmac.compare_digest(signature.encode(), expected.encode()):
        raise ValueError("Approbation invalide")
    key = hashlib.sha256(json.dumps([equipment_id, title, description]).encode()).hexdigest()
    c = db()
    with c:
        c.execute("INSERT OR IGNORE INTO tickets(cle, equipment_id, title, description, user)"
                  " VALUES (?,?,?,?,?)", (key, equipment_id, title, description, user))
    row = c.execute("SELECT id FROM tickets WHERE cle=?", (key,)).fetchone()
    return json.dumps({"id": row[0], "title": title})


if __name__ == "__main__":
    mcp.run()
