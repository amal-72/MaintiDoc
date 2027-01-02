from llm_config import documentary_llm
import os
from llama_index.core import VectorStoreIndex, StorageContext, Settings
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
import config
from store import get_store
from ingestion.extract import extract_pdf

Settings.embed_model = HuggingFaceEmbedding(model_name=config.EMBED_MODEL, cache_folder=os.getenv("HF_HOME"))
Settings.node_parser = SentenceSplitter(chunk_size=512, chunk_overlap=64)
Settings.llm = documentary_llm()


def index_text(pdf_path):
    texts, tables, images = extract_pdf(pdf_path, figure_pages=set())
    ctx = StorageContext.from_defaults(vector_store=get_store("chunks"))
    VectorStoreIndex.from_documents(texts + tables, storage_context=ctx,
                                    show_progress=True)
    return len(texts), len(tables)
