import asyncio, json, os, sys, uuid
from typing import Any, TypedDict
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from mcp_server import sign


async def _call(name, args):
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"], env=dict(os.environ))
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            res = await s.call_tool(name, args)
    return res


def call(name, **args):
    res = asyncio.run(_call(name, args))
    if res.isError:
        raise RuntimeError(res.content[0].text)
    return json.loads(res.content[0].text)


class State(TypedDict, total=False):
    user: str
    equipment_id: str
    probleme: str
    historique: list
    ouverts: list
    brouillon: dict
    resultat: Any


def consulter(s):
    eq = s["equipment_id"]
    return {"historique": call("get_equipment_history", equipment_id=eq),
            "ouverts": call("get_open_tickets", equipment_id=eq)}


def rediger(s):
    return {"brouillon": {
        "equipment_id": s["equipment_id"],
        "title": s["probleme"][:60],
        "description": f"Probleme : {s['probleme']}\nHistorique : {'; '.join(s['historique'])}"}}


def approuver(s):
    decision = interrupt({"brouillon": s["brouillon"], "tickets_ouverts": s["ouverts"]})
    if decision != "oui":
        return {"resultat": "Annule"}
    b = s["brouillon"]
    token = f"{s['user']}:{sign(s['user'], **b)}"
    return {"resultat": call("create_ticket", approval_token=token, **b)}


g = StateGraph(State)
g.add_node("consulter", consulter)
g.add_node("rediger", rediger)
g.add_node("approuver", approuver)
g.add_edge(START, "consulter")
g.add_edge("consulter", "rediger")
g.add_edge("rediger", "approuver")
g.add_edge("approuver", END)
app = g.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
    out = app.invoke({"user": "tech1", "equipment_id": sys.argv[1], "probleme": sys.argv[2]}, cfg)
    print(json.dumps(out["__interrupt__"][0].value, indent=2))
    decision = input("Approuver ? (oui/non) ").strip().lower()
    print(app.invoke(Command(resume=decision), cfg)["resultat"])
