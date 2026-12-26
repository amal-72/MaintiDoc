from qdrant_client import QdrantClient
from llama_index.vector_stores.qdrant import QdrantVectorStore
import config

client = QdrantClient(url=config.QDRANT_URL)


def get_store(name, dim=None):
    # Qdrant deduit la dimension a la premiere insertion
    return QdrantVectorStore(collection_name=name, client=client)


from llama_index.core.vector_stores.utils import metadata_dict_to_node


def payloads(name):
    if not client.collection_exists(name):
        return []
    points, _ = client.scroll(name, limit=10000, with_payload=True)
    nodes = [metadata_dict_to_node(p.payload) for p in points]
    return [{**n.metadata, "text": n.text} for n in nodes]
