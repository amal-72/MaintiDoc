import os
from functools import lru_cache
from sentence_transformers import CrossEncoder

DEFAULT = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


@lru_cache
def load(name):
    return CrossEncoder(name, max_length=512)


def rerank(query, passages, k):
    name = os.getenv("RERANKER", DEFAULT)
    if name == "none" or not passages:
        return passages[:k]
    scores = load(name).predict([(query, p["text"]) for p in passages])
    order = sorted(range(len(passages)), key=lambda i: scores[i], reverse=True)
    return [passages[i] for i in order[:k]]
