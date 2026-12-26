from llama_index.core import VectorStoreIndex, Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.postgres import PGVectorStore
import config

Settings.embed_model = HuggingFaceEmbedding(model_name=config.EMBED_MODEL)
Settings.llm = None

_store = PGVectorStore.from_params(
    table_name="chunks", embed_dim=config.EMBED_DIM, **config.DB)
_index = VectorStoreIndex.from_vector_store(_store)


def retrieve(query, k=4):
    nodes = _index.as_retriever(similarity_top_k=k).retrieve(query)
    return [{"page": n.metadata.get("page"),
             "score": round(n.score or 0, 3),
             "text": n.text} for n in nodes]


# ---------- Recherche d'images (CLIP) ----------
from sentence_transformers import SentenceTransformer
from llama_index.core.vector_stores import VectorStoreQuery

_img_store = PGVectorStore.from_params(
    table_name="images", embed_dim=config.CLIP_DIM, **config.DB)
_clip = None


def search_images(query, k=2):
    global _clip
    if _clip is None:
        _clip = SentenceTransformer(config.CLIP_MODEL)
    vec = _clip.encode(query).tolist()
    res = _img_store.query(VectorStoreQuery(query_embedding=vec, similarity_top_k=k))
    sims = res.similarities or [0] * len(res.nodes)
    return [{"page": n.metadata.get("page"), "path": n.metadata.get("image_path"),
             "score": round(s, 3), "caption": n.text}
            for n, s in zip(res.nodes, sims)]

# ---------- Fusion CLIP + descriptions ----------
from llama_index.core.vector_stores import MetadataFilters, MetadataFilter


def search_figures(query, k=2):
    """Fusion (RRF ponderee) : descriptions bge-m3 (poids 2) + similarite CLIP (poids 1)."""
    f = MetadataFilters(filters=[MetadataFilter(key="type", value="image_caption")])
    caps = _index.as_retriever(similarity_top_k=k + 1, filters=f).retrieve(query)
    clip = search_images(query, k=k + 1)
    info, score = {}, {}
    for rank, n in enumerate(caps):
        path = n.metadata.get("image_path")
        info[path] = {"page": n.metadata.get("page"), "path": path, "caption": n.text}
        score[path] = score.get(path, 0) + 2 / (60 + rank)
    for rank, r in enumerate(clip):
        info.setdefault(r["path"], r)
        score[r["path"]] = score.get(r["path"], 0) + 1 / (60 + rank)
    best = sorted(score, key=score.get, reverse=True)[:k]
    return [{**info[p], "score": round(score[p], 4)} for p in best]
