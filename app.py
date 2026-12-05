import os
import re
import time
import uuid

import pandas as pd
import streamlit as st

import config

st.set_page_config(page_title="MaintiDoc", page_icon="🔧", layout="wide")

REFUSAL_START = "Cette information ne figure pas"
EXAMPLES = [
    "What is scaled dot-product attention?",
    "Et combien de têtes utilise-t-on ?",
    "Show the multi-head attention diagram",
    "What BLEU score does the Transformer reach?",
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

for key, default in [("pdf_path", "data/attention.pdf"), ("history", []),
                     ("thread", str(uuid.uuid4()))]:
    if key not in st.session_state:
        st.session_state[key] = default


# ---------------- Utilitaires ----------------
def _connect():
    import psycopg2
    d = config.DB
    return psycopg2.connect(dbname=d["database"], host=d["host"], port=d["port"],
                            user=d["user"], password=d["password"], connect_timeout=3)


@st.cache_data(ttl=20, show_spinner=False)
def health():
    s = {"db": False, "ollama": False, "llm": False, "chunks": 0, "images": 0}
    try:
        conn = _connect()
        s["db"] = True
        with conn.cursor() as cur:
            for key, table in (("chunks", "data_chunks"), ("images", "data_images")):
                try:
                    cur.execute(f"SELECT count(*) FROM {table}")
                    s[key] = cur.fetchone()[0]
                except Exception:
                    conn.rollback()
        conn.close()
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


@st.cache_data(ttl=30, show_spinner=False)
def db_df(sql):
    conn = _connect()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            cols = [c[0] for c in cur.description]
        return pd.DataFrame(rows, columns=cols)
    finally:
        conn.close()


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
                st.markdown(f"**Page {p['page']}** · score {p['score']}")
                st.caption(p["text"][:450] + ("…" if len(p["text"]) > 450 else ""))

    pdf = st.session_state.pdf_path
    if show_sources and m["pages"] and os.path.exists(pdf):
        with st.expander("🖼 Pages sources"):
            cols = st.columns(min(len(m["pages"]), 3))
            for col, p in zip(cols, m["pages"][:3]):
                col.image(render_page(pdf, p), caption=f"page {p}", width="stretch")


def export_md():
    lines = ["# Conversation MaintiDoc", ""]
    for m in st.session_state.history:
        who = "Question" if m["role"] == "user" else "Réponse"
        lines += [f"**{who}** : {m['content']}", ""]
    return "\n".join(lines)


# ---------------- Barre latérale ----------------
h = health()


def pill(ok, label):
    return f'<div class="status"><span class="dot {"ok" if ok else "ko"}"></span>{label}</div>'


st.sidebar.title("🔧 MaintiDoc")
st.sidebar.caption("Assistant documentaire : texte, figures, sources citées")
st.sidebar.markdown(
    pill(h["db"], "Base PGVector")
    + pill(h["ollama"], "Ollama")
    + pill(h["llm"], f"Modèle {config.LLM_MODEL}"),
    unsafe_allow_html=True)

st.sidebar.divider()
st.sidebar.subheader("📘 Document")
upload = st.sidebar.file_uploader("Charger un PDF", type="pdf")
if upload and st.sidebar.button("Indexer le PDF", type="primary", width="stretch"):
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
  <p style="font-size:.85rem;opacity:.8">RAG multimodal · PGVector · CLIP · Qwen via Ollama · agent LangChain</p>
</div>
""", unsafe_allow_html=True)

tab_chat, tab_kb, tab_arch = st.tabs(["💬 Assistant", "🗂 Base de connaissances", "🧭 Architecture"])

# ---------------- Onglet base de connaissances ----------------
with tab_kb:
    c1, c2, c3 = st.columns(3)
    c1.metric("Passages indexés", h["chunks"])
    c2.metric("Figures indexées", h["images"])
    c3.metric("Document actif", os.path.basename(st.session_state.pdf_path))

    if not h["db"]:
        st.error("Base PGVector injoignable : lance Docker puis `docker compose up -d`.")
    else:
        try:
            st.subheader("Contenu de la base")
            st.dataframe(db_df(
                "SELECT metadata_->>'source' AS document, metadata_->>'type' AS type, "
                "count(*) AS nombre FROM data_chunks GROUP BY 1, 2 ORDER BY 1, 2"),
                hide_index=True, width="stretch")

            figs = db_df("SELECT metadata_->>'page' AS page, metadata_->>'image_path' AS path, "
                         "text FROM data_images ORDER BY 1")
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
    if os.path.exists(pdf):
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
      "LlamaIndex\n(texte)" -> "BGE-M3\nembeddings" -> PGVector;
      "PyMuPDF\n(tableaux, figures)" -> "CLIP\n+ description VLM" -> PGVector; }
    ''')
    st.subheader("Flux de requête")
    st.graphviz_chart(r'''
    digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#f1ecff",
      fontname="Helvetica", fontcolor="#1b1b1b"];
      Streamlit -> "Agent LangChain"; "Agent LangChain" -> "search_text";
      "Agent LangChain" -> "search_images"; "search_text" -> PGVector;
      "search_images" -> PGVector; PGVector -> "Qwen (Ollama)" -> "Réponse + sources"; }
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
                st.error("Impossible de répondre. Vérifie que Docker (base PGVector) et "
                         f"Ollama sont lancés. Détail : {e}")
            if msg:
                show_answer(msg["content"], animate=True)
                show_extras(msg, show_sources)
                st.session_state.history += [
                    {"role": "user", "content": question, "pages": [], "images": [], "tools": []},
                    msg]