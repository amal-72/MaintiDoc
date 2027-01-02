import glob
import os
import re
import time
import uuid

import pandas as pd
import streamlit as st

import config
from store import client, payloads
from ingestion.catalogue import doc_meta

st.set_page_config(page_title="MaintiDoc", page_icon="🔧", layout="wide")

REFUSAL_START = "Cette information ne figure pas"
EXAMPLES = [
    "How to prime the pump before start-up?",
    "How to check motor insulation resistance?",
    "slip ring brush holder maintenance",
    "What is the recipe for pizza?",
]

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1150px;}
.hero {padding: 1.4rem 1.8rem; border-radius: 18px; margin-bottom: 1rem;
       background: linear-gradient(135deg, #1a73e8 0%, #6c47ff 100%);}
.hero h1 {margin: 0; font-size: 2rem; color: #fff !important;}
.hero p {margin: .35rem 0 0 0; color: #fff; opacity: .92;}
.badge {display: inline-block; padding: 2px 10px; border-radius: 12px;
        font-size: .78rem; margin: 0 6px 6px 0;}
.b-tool {background: rgba(108,71,255,.22);}
.b-page {background: rgba(26,115,232,.22);}
.b-time {background: rgba(128,128,128,.22);}
.dot {display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 8px;}
.ok {background: #2ecc71;}
.ko {background: #e74c3c;}
.status {font-size: .88rem; margin: 2px 0;}
</style>
""", unsafe_allow_html=True)

for key, default in [("pdf_path", "data/corpus/pompes/grundfos-ls.pdf"), ("history", []),
                     ("thread", str(uuid.uuid4()))]:
    if key not in st.session_state:
        st.session_state[key] = default


# ---------------- Utilitaires ----------------


@st.cache_data(ttl=20, show_spinner=False)
def health():
    s = {"db": False, "ollama": False, "llm": False, "chunks": 0, "images": 0}
    try:
        client.get_collections()
        s["db"] = True
        for name in ("chunks", "images"):
            if client.collection_exists(name):
                s[name] = client.count(name, exact=True).count
    except Exception:
        pass
    try:
        import ollama
        names = [m.model for m in ollama.list().models]
        s["ollama"] = True
        s["llm"] = any(n == config.LLM_MODEL or n.startswith(config.LLM_MODEL) for n in names)
    except Exception:
        pass
    return s




@st.cache_data(show_spinner=False)
def render_page(pdf_path, page, dpi=130):
    import pymupdf
    return pymupdf.open(pdf_path)[page - 1].get_pixmap(dpi=dpi).tobytes("png")


def stream(text):
    for word in re.split(r"(\s+)", text):
        yield word
        time.sleep(0.012)


def show_answer(text, animate=False):
    if text.startswith(REFUSAL_START):
        st.warning(text, icon="⚠️")
    elif animate:
        st.write_stream(stream(text))
    else:
        st.write(text)


def show_extras(m, show_sources):
    html = "".join(f'<span class="badge b-tool">🛠 {t}</span>' for t in m["tools"])
    html += "".join(f'<span class="badge b-page">p.{p}</span>' for p in m["pages"])
    if m.get("secs") is not None:
        html += f'<span class="badge b-time">⏱ {m["secs"]} s</span>'
    if html:
        st.markdown(html, unsafe_allow_html=True)

    imgs = [i for i in m["images"] if os.path.exists(i)]
    if imgs:
        cols = st.columns(len(imgs))
        for col, path in zip(cols, imgs):
            found = re.match(r"p(\d+)_", os.path.basename(path))
            col.image(path, caption=f"Figure, page {found.group(1)}" if found else "Figure",
                      width=320)

    if m.get("passages"):
        with st.expander("📄 Passages les plus proches de la question"):
            for p in m["passages"]:
                st.markdown(f"**{p['source']}, page {p['page']}** · score {p['score']}")
                st.caption(p["text"][:450] + ("…" if len(p["text"]) > 450 else ""))

    refs = re.findall(r"([\w.-]+\.pdf) p\.(\d+)", m.get("content", ""))
    if show_sources and refs:
        with st.expander("Pages sources"):
            cols = st.columns(min(len(refs), 3))
            for col, (name, page) in zip(cols, refs[:3]):
                files = glob.glob(f"data/**/{name}", recursive=True)
                if files and can_read(files[0]):
                    col.image(render_page(files[0], int(page)),
                              caption=f"{name}, page {page}", width="stretch")


def export_md():
    lines = ["# Conversation MaintiDoc", ""]
    for m in st.session_state.history:
        who = "Question" if m["role"] == "user" else "Réponse"
        lines += [f"**{who}** : {m['content']}", ""]
    return "\n".join(lines)


# ---------------- Barre latérale ----------------
from access import set_role
role = os.getenv("MAINTIDOC_ROLE", "technicien")
user = {"user": role, "role": role}
set_role(role)

if st.session_state.get("user") != user["user"]:
    st.session_state.user = user["user"]
    st.session_state.history = []
    st.session_state.thread = str(uuid.uuid4())
    st.session_state.pop("pending", None)


def visible(name):
    return [x for x in payloads(name)
            if x.get("actif") and user["role"] in x.get("roles_autorises", [])]


def can_read(path):
    try:
        m = doc_meta(os.path.basename(path))
    except ValueError:
        return False
    return m["actif"] and user["role"] in m["roles_autorises"]


h = health()


def pill(ok, label):
    return f'<div class="status"><span class="dot {"ok" if ok else "ko"}"></span>{label}</div>'


st.sidebar.title("🔧 MaintiDoc")
st.sidebar.caption("Assistant documentaire : texte, figures, sources citées")
st.sidebar.markdown(
    pill(h["db"], "Base Qdrant")
    + pill(h["ollama"], "Ollama")
    + pill(h["llm"], f"Modèle {config.LLM_MODEL}"),
    unsafe_allow_html=True)

st.sidebar.divider()
st.sidebar.subheader("📘 Document")
upload = st.sidebar.file_uploader("Charger un PDF", type="pdf")
if upload and st.sidebar.button("Indexer le PDF", type="primary", width="stretch"):
    try:
        doc_meta(upload.name)
    except ValueError as e:
        st.sidebar.error(str(e))
        st.stop()
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data", upload.name)
    with open(path, "wb") as f:
        f.write(upload.getbuffer())
    from ingestion.pipeline import ingest
    with st.spinner("Extraction et indexation (quelques minutes)..."):
        t, tb, im = ingest(path)
    st.session_state.pdf_path = path
    st.cache_data.clear()
    st.sidebar.success(f"{t} pages, {tb} tableaux, {im} images indexés")
st.sidebar.info(f"Actif : {os.path.basename(st.session_state.pdf_path)}")

st.sidebar.divider()
st.sidebar.subheader("💡 Questions d'exemple")
for i, ex in enumerate(EXAMPLES):
    if st.sidebar.button(ex, key=f"ex{i}", width="stretch"):
        st.session_state.pending = ex

st.sidebar.divider()
show_sources = st.sidebar.toggle("Afficher les pages sources", value=True)
if st.sidebar.button("🗑 Nouvelle conversation", width="stretch"):
    st.session_state.history = []
    st.session_state.thread = str(uuid.uuid4())
    st.rerun()
if st.session_state.history:
    st.sidebar.download_button("⬇ Exporter la conversation", export_md(),
                               file_name="conversation_maintidoc.md", width="stretch")

timed = [m["secs"] for m in st.session_state.history
         if m["role"] == "assistant" and m.get("secs") is not None]
if timed:
    st.sidebar.caption(f"Session : {len(timed)} réponse(s), "
                       f"{round(sum(timed) / len(timed))} s en moyenne")

# ---------------- En-tête ----------------
st.markdown("""
<div class="hero">
  <h1>🔧 MaintiDoc</h1>
  <p>Posez vos questions techniques : chaque réponse cite ses pages sources.</p>
  <p style="font-size:.85rem;opacity:.8">RAG multimodal · Qdrant · CLIP · Qwen via Ollama · agent LangChain</p>
</div>
""", unsafe_allow_html=True)

tab_chat, tab_kb, tab_arch, tab_photo, tab_maintenance = st.tabs(
    ["💬 Assistant", "🗂 Base de connaissances", "🧭 Architecture", "Photo", "Maintenance"])

# ---------------- Onglet base de connaissances ----------------
with tab_kb:
    c1, c2, c3 = st.columns(3)
    c1.metric("Passages indexés", len(visible("chunks")) if h["db"] else 0)
    c2.metric("Figures indexées", len(visible("images")) if h["db"] else 0)
    c3.metric("Document actif", os.path.basename(st.session_state.pdf_path))

    if not h["db"]:
        st.error("Base Qdrant injoignable : lance Docker puis `docker compose up -d`.")
    else:
        try:
            st.subheader("Contenu de la base")
            import pandas as pd
            rows = pd.DataFrame(visible("chunks"), columns=["source", "type"]).fillna("texte")
            st.dataframe(rows.value_counts().reset_index(name="nombre"),
                         hide_index=True, width="stretch")

            figs = pd.DataFrame(visible("images"), columns=["page", "image_path", "text"])
            figs = figs.rename(columns={"image_path": "path"}).sort_values("page")
            if len(figs):
                st.subheader("Figures indexées")
                cols = st.columns(min(len(figs), 3))
                for col, (_, r) in zip(cols, figs.iterrows()):
                    if os.path.exists(r["path"]):
                        col.image(r["path"], caption=f"page {r['page']}", width=300)
                    col.caption(r["text"][:260] + "…")
        except Exception as e:
            st.warning(f"Lecture de la base impossible : {e}")

    pdf = st.session_state.pdf_path
    if os.path.exists(pdf) and can_read(pdf):
        import pymupdf
        st.subheader("Visionneuse du PDF")
        n_pages = len(pymupdf.open(pdf))
        page = st.slider("Page", 1, n_pages, 1)
        st.image(render_page(pdf, page), width=620)

# ---------------- Onglet architecture ----------------
with tab_arch:
    st.subheader("Flux d'indexation")
    st.graphviz_chart(r'''
    digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#eef3ff",
      fontname="Helvetica", fontcolor="#1b1b1b"];
      PDF -> "LlamaIndex\n(texte)"; PDF -> "PyMuPDF\n(tableaux, figures)";
      "LlamaIndex\n(texte)" -> "BGE-M3\nembeddings" -> Qdrant;
      "PyMuPDF\n(tableaux, figures)" -> "CLIP\n+ description VLM" -> Qdrant; }
    ''')
    st.subheader("Flux de requête")
    st.graphviz_chart(r'''
    digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#f1ecff",
      fontname="Helvetica", fontcolor="#1b1b1b"];
      Streamlit -> "Agent LangChain"; "Agent LangChain" -> "search_text";
      "Agent LangChain" -> "search_images"; "search_text" -> Qdrant;
      "search_images" -> Qdrant; Qdrant -> "Qwen (Ollama)" -> "Réponse + sources"; }
    ''')

# ---------------- Onglet assistant ----------------
question = st.chat_input("Pose ta question sur le document") or st.session_state.pop("pending", None)

with tab_chat:
    if not st.session_state.history and not question:
        st.info("Pose une question ou choisis un exemple. Si l'information n'est pas "
                "dans le document, MaintiDoc le dit au lieu d'inventer. "
                "La première question est plus lente (chargement des modèles).")
        cols = st.columns(2)
        for i, ex in enumerate(EXAMPLES):
            with cols[i % 2]:
                if st.button(f"💡 {ex}", key=f"w{i}", width="stretch"):
                    st.session_state.pending = ex
                    st.rerun()

    for m in st.session_state.history:
        with st.chat_message(m["role"], avatar="🔧" if m["role"] == "assistant" else None):
            if m["role"] == "assistant":
                show_answer(m["content"])
                show_extras(m, show_sources)
            else:
                st.write(m["content"])

    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant", avatar="🔧"):
            first = not any(m["role"] == "assistant" for m in st.session_state.history)
            label = ("Chargement des modèles puis recherche (environ 40 s)..." if first
                     else "Recherche et rédaction (15 à 30 s)...")
            msg = None
            try:
                from agent.agent import ask
                with st.spinner(label):
                    t0 = time.time()
                    text, pages, images, tools = ask(question, thread_id=st.session_state.thread)
                    secs = round(time.time() - t0)
                passages = []
                if "search_text" in tools:
                    try:
                        from retrieval.search import retrieve
                        passages = retrieve(question, k=3)
                    except Exception:
                        pass
                msg = {"role": "assistant", "content": text, "pages": pages,
                       "images": images, "tools": tools, "secs": secs, "passages": passages}
            except Exception as e:
                st.error("Impossible de répondre. Vérifie que Docker (base Qdrant) et "
                         f"Ollama sont lancés. Détail : {e}")
            if msg:
                show_answer(msg["content"], animate=True)
                show_extras(msg, show_sources)
                st.session_state.history += [
                    {"role": "user", "content": question, "pages": [], "images": [], "tools": []},
                    msg]


with tab_photo:
    photo = st.file_uploader("Photo d'un equipement", type=["jpg", "jpeg", "png"])
    with st.form("photo_form"):
        q = st.text_input("Votre question sur cette photo")
        go = st.form_submit_button("Analyser la photo")
    if photo:
        st.image(photo, width=400)
        if go:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as f:
                f.write(photo.getvalue())
            try:
                with st.spinner("Analyse (quelques minutes)..."):
                    from vision.photo import answer
                    r = answer(f.name, q)
            finally:
                os.remove(f.name)
            st.write(f"Equipement identifie : {r.analyse.equipement}")
            if r.demande_clarification:
                st.warning(r.demande_clarification)
            else:
                st.write(r.reponse)
                st.caption(" | ".join(r.citations))
                for note in r.incertitudes:
                    st.info(note)


with tab_maintenance:
    if "maintenance_result" in st.session_state:
        st.write(st.session_state.pop("maintenance_result"))
    st.subheader("Historique et tickets")
    equipment = st.text_input("Identifiant de l'équipement", value="P-101", key="maintenance_equipment")
    if st.button("Consulter l'équipement", key="maintenance_consult"):
        try:
            from workflow_ticket import call
            with st.spinner("Consultation MCP..."):
                history = call("get_equipment_history", equipment_id=equipment)
                tickets = call("get_open_tickets", equipment_id=equipment)
            st.write("Historique")
            st.write(history)
            st.write("Tickets ouverts")
            st.write(tickets)
        except Exception as exc:
            st.error(f"Consultation indisponible : {exc}")

    st.subheader("Préparer un brouillon")
    with st.form("maintenance_draft_form"):
        problem = st.text_area("Description du problème")
        prepare = st.form_submit_button("Préparer le brouillon")
    if prepare and equipment.strip() and problem.strip():
        try:
            from uuid import uuid4
            from workflow_ticket import app as workflow
            cfg = {"configurable": {"thread_id": str(uuid4())}}
            with st.spinner("Préparation..."):
                result = workflow.invoke({"user": "tech1", "equipment_id": equipment,
                                          "probleme": problem}, cfg)
            st.session_state.maintenance_draft = (cfg, result["__interrupt__"][0].value["brouillon"])
        except Exception as exc:
            st.error(f"Préparation indisponible : {exc}")
    if "maintenance_draft" in st.session_state:
        cfg, draft = st.session_state.maintenance_draft
        st.write(draft)
        left, right = st.columns(2)
        approved = left.button("Approuver ce brouillon", key="maintenance_approve")
        cancelled = right.button("Annuler ce brouillon", key="maintenance_cancel")
        if approved or cancelled:
            try:
                from langgraph.types import Command
                from workflow_ticket import app as workflow
                result = workflow.invoke(Command(resume="oui" if approved else "non"), cfg)
            except Exception as exc:
                st.error(f"Décision indisponible : {exc}")
            else:
                st.session_state.maintenance_result = result.get("resultat")
                del st.session_state.maintenance_draft
                st.rerun()


    st.subheader("Démonstration automatisée")
    if st.button("Tester le workflow sur une base temporaire", key="maintenance_test"):
        import subprocess
        import sys
        with st.spinner("Test du workflow local..."):
            result = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "test_workflow_integration", "-v"],
                capture_output=True, text=True, timeout=180)
        if result.returncode == 0:
            st.success("Préparation, approbation et annulation vérifiées sur une base temporaire.")
        else:
            st.error("Le test du workflow a échoué.")
        with st.expander("Résultat du test"):
            st.code((result.stdout + result.stderr)[-4000:])
