import asyncio, os, secrets

os.environ["MAINTIDOC_ROLE"] = "technicien"

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from langgraph.types import Command
from documentary_client import DocumentaryClient
from workflow_ticket import app as workflow

ALLOWED = os.getenv("MAINTIDOC_TG_ID", "")
PENDING = {}
backend = DocumentaryClient()


async def reply(u, text):
    await u.message.reply_text(str(text)[:4000])


async def allowed(u):
    if str(u.effective_user.id) == ALLOWED:
        return True
    await reply(u, f"Acces refuse. Votre identifiant : {u.effective_user.id}")
    return False


async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if await allowed(u):
        await reply(u, "/ask, /history, /tickets, /create_ticket, /approve, /cancel, ou une photo avec une question en legende")


async def ask_cmd(u, c):
    if not await allowed(u):
        return
    q = " ".join(c.args)
    if not q:
        return await reply(u, "Usage : /ask votre question")
    await reply(u, "Je cherche...")
    result = await backend.ask(q, thread_id=str(u.effective_user.id))
    await reply(u, result["answer"])


async def photo(u, c):
    if not await allowed(u):
        return
    q = (u.message.caption or "").removeprefix("/analyze").strip()
    await reply(u, "J'analyse la photo...")
    f = await u.message.photo[-1].get_file()
    image = await f.download_as_bytearray()
    result = await backend.analyze(bytes(image), q)
    await reply(u, result.get("reponse") or result.get("demande_clarification") or "Analyse indisponible.")


async def consult(u, c, tool):
    if not await allowed(u):
        return
    if len(c.args) != 1:
        return await reply(u, "Indiquez l'equipement, par exemple P-101")
    resource = "history" if tool == "get_equipment_history" else "tickets"
    await reply(u, await backend.equipment(c.args[0], resource))


async def history(u, c):
    await consult(u, c, "get_equipment_history")


async def tickets(u, c):
    await consult(u, c, "get_open_tickets")


async def create(u, c):
    if not await allowed(u):
        return
    if len(c.args) < 2:
        return await reply(u, "Usage : /create_ticket P-101 description")
    cfg = {"configurable": {"thread_id": secrets.token_hex(8)}}
    data = {"user": "tech1", "equipment_id": c.args[0], "probleme": " ".join(c.args[1:])}
    out = await asyncio.to_thread(workflow.invoke, data, cfg)
    code = secrets.token_hex(3)
    PENDING[u.effective_user.id] = (code, cfg)
    b = out["__interrupt__"][0].value["brouillon"]
    await reply(u, f"{b['equipment_id']}\n{b['title']}\n{b['description']}\n\n/approve {code}  ou  /cancel")


async def decide(u, c, decision):
    if not await allowed(u):
        return
    pending = PENDING.get(u.effective_user.id)
    if not pending or (decision == "oui" and c.args != [pending[0]]):
        return await reply(u, "Aucun brouillon correspondant")
    del PENDING[u.effective_user.id]
    out = await asyncio.to_thread(workflow.invoke, Command(resume=decision), pending[1])
    await reply(u, out["resultat"])


async def approve(u, c):
    await decide(u, c, "oui")


async def cancel(u, c):
    await decide(u, c, "non")


async def error(u, c):
    print("Erreur :", type(c.error).__name__, c.error)
    if u and u.message:
        await reply(u, "Erreur, voir le terminal.")


bot = Application.builder().token(os.environ["TELEGRAM_TOKEN"]).connect_timeout(30).read_timeout(30).get_updates_connect_timeout(30).build()
for name, fn in [("start", start), ("ask", ask_cmd), ("history", history), ("tickets", tickets),
                 ("create_ticket", create), ("approve", approve), ("cancel", cancel)]:
    bot.add_handler(CommandHandler(name, fn))
bot.add_handler(MessageHandler(filters.PHOTO, photo))
bot.add_error_handler(error)
import logging; logging.getLogger("httpx").setLevel(logging.WARNING); bot.run_polling(bootstrap_retries=-1)
