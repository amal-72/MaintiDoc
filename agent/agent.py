import re
import config
from access import get_role
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama
from retrieval.search import retrieve, retrieve_dense, search_figures as _search_images
from rag.citations import cited_passages, context_passages, format_sources, REFERENCE, normalize_inline_references
from rag.schemas import GeneratedAnswer

MIN_SCORE = 0.50
REFUSAL = "Cette information ne figure pas dans le document."


def _cut(s, n=600):
    s = s.strip()
    if len(s) <= n:
        return s
    s = s[:n]
    return s[:s.rfind(".") + 1] if "." in s else s

ROUTER_PROMPT = (
    "Tu choisis l'outil de recherche adapte a la question. "
    "search_text : explications, definitions, formules, resultats chiffres. "
    "search_images : quand on demande de montrer un schema, une figure ou un diagramme "
    "(requete en anglais de preference). Appelle toujours au moins un outil. "
    "Si la question est un suivi, reformule la requete avec le contexte de l'historique."
)

GEN_PROMPT = (
    "Tu es MaintiDoc, un assistant documentaire. Reponds UNIQUEMENT avec le contexte "
    "fourni, sans connaissances generales. Si le contexte ne contient pas la reponse, "
    f"reponds exactement : '{REFUSAL}'. Reponds en quelques phrases, dans la langue "
    "de la question. Ne recopie pas les chemins de fichiers. "
    "Une consigne de stockage ne repond pas a une question sur la maintenance "
    "en service. Si le contexte dit ou trouver la valeur (plaque signaletique), dis-le."
)


GEN_PROMPT += (" Renseigne references avec le nom exact du document et la page des passages "
               "qui justifient la réponse. Si tu ne disposes pas de preuve, laisse references vide. "
               "Place le texte de réponse dans answer, sans marqueurs de citation.")


@tool
def search_text(query: str, k: int = 3) -> str:
    """Cherche des passages de texte (explications, formules, resultats) dans le document."""
    res = retrieve(query, k=k)
    if not res:
        return "Aucun passage."
    return "\n\n".join(f"[doc:{r['source']}][p.{r['page']}] {r['text']}" for r in res)


@tool
def search_images(query: str) -> str:
    """Cherche un schema ou une figure du document (requete de preference en anglais)."""
    res = _search_images(query, k=2)
    if not res:
        return "Aucune image."
    return "\n\n".join(f"[doc:{r['source']}][p.{r['page']}] image: {r['path']}\nDescription: {_cut(r['caption'])}"
                       for r in res)


TOOLS = {t.name: t for t in (search_text, search_images)}
_llm = ChatOllama(model=config.LLM_MODEL, temperature=0, num_ctx=6144, num_predict=600, repeat_penalty=1.15)
_router = _llm.bind_tools(list(TOOLS.values()))
_memory = {}     # thread_id -> [(question, reponse)]


def _choose_tools(question, history):
    prompt = f"Historique:\n{history}\n\nQuestion: {question}" if history else question
    ai = _router.invoke([SystemMessage(ROUTER_PROMPT), HumanMessage(prompt)])
    calls = [(c["name"], c["args"].get("query") or question)
             for c in (getattr(ai, "tool_calls", None) or []) if c["name"] in TOOLS]
    return calls[:2] or [("search_text", question)]      # repli si aucun outil choisi


def language_rule(q):
    french = re.search(r"[\u00e0\u00e7\u00e8\u00e9\u00ea]|\b(le|la|les|une?|des|du|comment|quels?|quelle|pour)\b", q, re.I)
    return "Reponds en francais." if french else "Answer in English only."


def ask_with_citations(question, thread_id="default", k=3):
    if k < 1:
        raise ValueError("k must be positive")
    hist = [] if thread_id is None else _memory.setdefault((get_role(), thread_id), [])
    history = "\n".join(f"Q: {q}\nR: {a[:300]}" for q, a in hist[-2:])

    # garde-fou : question trop eloignee du document
    top = retrieve_dense(question, k=1)
    if not top or top[0]["score"] < MIN_SCORE:
        hist.append((question, REFUSAL))
        return REFUSAL, [], [], [], []

    calls = _choose_tools(question, history)
    if not history:
        calls = list(dict.fromkeys((n, question if n == "search_text" else q) for n, q in calls))
    results = [TOOLS[name].invoke({"query": q, "k": k} if name == "search_text" else {"query": q})
               for name, q in calls]
    tool_text = "\n\n".join(results)

    pages = sorted({int(p) for p in re.findall(r"\[p\.(\d+)\]", tool_text)})
    found = set(re.findall(r"\[doc:(.+?)\]\[p\.(\d+)\]", tool_text))
    refs = ", ".join(f"{d} p.{n}" for d, n in sorted(found, key=lambda x: (x[0], int(x[1]))))
    images = list(dict.fromkeys(re.findall(r"image: (\S+)", tool_text)))

    context = tool_text[:8000]
    prompt = (f"Historique:\n{history}\n\n" if history else "") + \
             f"Contexte:\n{context}\n\nQuestion: {question}\n\n{language_rule(question)}"
    structured = _llm.with_structured_output(GeneratedAnswer, method="json_schema")
    generated = structured.invoke([SystemMessage(GEN_PROMPT), HumanMessage(prompt)])
    if generated is None:
        text = REFUSAL
    else:
        text = normalize_inline_references(generated.answer.strip(), generated.references)
        if not text.startswith(REFUSAL[:25]):
            markers = " ".join(f"[doc:{r.source}][p.{r.page}]" for r in generated.references)
            text = f"{text}\n{markers}".strip()

    if text.startswith(REFUSAL[:25]) and images:
        figures = [(key, value.split("Description:", 1)[-1].strip())
                   for key, value in context_passages(context).items()
                   if value.startswith("image:") and "Description:" in value]
        text = "Figures trouvees :\n" + "\n".join(
            f"- {source} p.{page} : {description}" for (source, page), description in figures)
        citations = [{"source": source, "page": page, "passage": description}
                     for (source, page), description in figures]
    elif text.startswith(REFUSAL[:25]):
        citations = []
    else:
        citations = cited_passages(text, context)
        requested = {(m.group(1), int(m.group(2))) for m in REFERENCE.finditer(text)}
        if not citations or len(citations) != len(requested):
            text, citations = REFUSAL, []
    if citations:
        pages = sorted({c["page"] for c in citations})
        text += "\n\nSources :\n" + format_sources(citations)
    else:
        pages, images = [], []
    hist.append((question, text))
    return text, pages, images, [name for name, _ in calls], citations


def ask(question, thread_id="default", k=3):
    return ask_with_citations(question, thread_id=thread_id, k=k)[:4]


