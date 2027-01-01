from llm_config import documentary_llm
import os
from llama_index.core import VectorStoreIndex, Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from store import get_store
from qdrant_client import models
from access import get_role
import config

Settings.embed_model = HuggingFaceEmbedding(model_name=config.EMBED_MODEL, cache_folder=os.getenv("HF_HOME"))
Settings.llm = documentary_llm()

_store = get_store("chunks")
_index = VectorStoreIndex.from_vector_store(_store)


def allowed(kind=None):
    must = [
        models.FieldCondition(key="roles_autorises",
                              match=models.MatchValue(value=get_role() or "-")),
        models.FieldCondition(key="actif", match=models.MatchValue(value=True)),
    ]
    if kind:
        must.append(models.FieldCondition(key="type",
                                          match=models.MatchValue(value=kind)))
    return {"qdrant_filters": models.Filter(must=must)}


def retrieve_dense(query, k=4):
    nodes = _index.as_retriever(similarity_top_k=k, vector_store_kwargs=allowed()).retrieve(query)
    return [{"source": n.metadata.get("source"), "page": n.metadata.get("page"),
             "score": round(n.score or 0, 3),
             "text": n.text} for n in nodes]


# ---------- Recherche d'images (CLIP) ----------
from sentence_transformers import SentenceTransformer
from llama_index.core.vector_stores import VectorStoreQuery

_img_store = get_store("images")
_clip = None


def search_images(query, k=2):
    global _clip
    if _clip is None:
        _clip = SentenceTransformer(config.CLIP_TEXT_MODEL)
    vec = _clip.encode(query).tolist()
    res = _img_store.query(VectorStoreQuery(query_embedding=vec, similarity_top_k=k), **allowed())
    sims = res.similarities or [0] * len(res.nodes)
    return [{"source": n.metadata.get("source"), "page": n.metadata.get("page"), "path": n.metadata.get("image_path"),
             "score": round(s, 3), "caption": n.text}
            for n, s in zip(res.nodes, sims)]

# ---------- Fusion CLIP + descriptions ----------
from llama_index.core.vector_stores import MetadataFilters, MetadataFilter


from retrieval.fusion import fuse_figures


def search_caption_images(query, k=4):
    nodes = _index.as_retriever(similarity_top_k=k,
                                vector_store_kwargs=allowed("image_caption")).retrieve(query)
    return [{"source": n.metadata.get("source"), "page": n.metadata.get("page"),
             "path": n.metadata.get("image_path"), "caption": n.text,
             "score": round(n.score or 0, 3)}
            for n in nodes if n.metadata.get("image_path")]


def search_figures(query, k=2):
    visual = search_images(query, k=k * 2)
    captions = search_caption_images(query, k=k * 2)
    return fuse_figures(visual, captions, k=k)


from retrieval.rerank import rerank


def retrieve(query, k=4):
    return rerank(query, retrieve_dense(query, k=20), k)
