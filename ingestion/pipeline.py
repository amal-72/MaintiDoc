from ingestion.catalogue import doc_meta
import os
from qdrant_client import models
from store import client
from ingestion.index_text import index_text
from ingestion.index_images import index_images


def _purge(source):
    match = models.FieldCondition(key="source",
                                  match=models.MatchValue(value=source))
    for name in ("chunks", "images"):
        if client.collection_exists(name):
            client.delete(collection_name=name,
                          points_selector=models.FilterSelector(
                              filter=models.Filter(must=[match])))


def ingest(pdf_path):
    doc_meta(os.path.basename(pdf_path))
    _purge(os.path.basename(pdf_path))
    n_text, n_tab = index_text(pdf_path)
    n_img = index_images(pdf_path)
    return n_text, n_tab, n_img

