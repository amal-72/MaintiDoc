from llama_index.core import VectorStoreIndex, StorageContext, Settings
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.postgres import PGVectorStore
import config
from ingestion.extract import extract_pdf

Settings.embed_model = HuggingFaceEmbedding(model_name=config.EMBED_MODEL)
Settings.node_parser = SentenceSplitter(chunk_size=512, chunk_overlap=64)
Settings.llm = None


def get_store(table, dim):
    return PGVectorStore.from_params(table_name=table, embed_dim=dim, **config.DB)


def index_text(pdf_path):
    texts, tables, images = extract_pdf(pdf_path)
    store = get_store("chunks", config.EMBED_DIM)
    ctx = StorageContext.from_defaults(vector_store=store)
    VectorStoreIndex.from_documents(texts + tables, storage_context=ctx,
                                    show_progress=True)
    return len(texts), len(tables)
