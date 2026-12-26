import ollama
from PIL import Image
from sentence_transformers import SentenceTransformer
from llama_index.core import Document, VectorStoreIndex, StorageContext, Settings
from llama_index.core.schema import TextNode
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.postgres import PGVectorStore
import config
from ingestion.extract import extract_pdf

Settings.embed_model = HuggingFaceEmbedding(model_name=config.EMBED_MODEL)
Settings.llm = None

PROMPT = ("Describe this technical figure precisely in 3 sentences: "
          "its components, the flow between them, and any visible text.")


def caption(path):
    r = ollama.chat(model=config.VLM_MODEL,
                    messages=[{"role": "user", "content": PROMPT, "images": [path]}],
                    options={"temperature": 0, "num_predict": 200})
    return r["message"]["content"].strip()


def index_images(pdf_path):
    _, _, images = extract_pdf(pdf_path)
    clip = SentenceTransformer(config.CLIP_MODEL)
    img_nodes, cap_docs = [], []
    for im in images:
        print("description de", im["path"], "...")
        cap = caption(im["path"])
        print("  ->", cap[:120])
        meta = {"page": im["page"], "image_path": im["path"],
                "source": im["source"]}
        vec = clip.encode(Image.open(im["path"]).convert("RGB")).tolist()
        img_nodes.append(TextNode(text=cap, embedding=vec,
                                  metadata={**meta, "type": "image"}))
        cap_docs.append(Document(text=cap,
                                 metadata={**meta, "type": "image_caption"}))

    # 1) vecteurs CLIP -> table images
    PGVectorStore.from_params(table_name="images", embed_dim=config.CLIP_DIM,
                              **config.DB).add(img_nodes)
    # 2) descriptions -> table chunks (meme espace que le texte)
    store = PGVectorStore.from_params(table_name="chunks",
                                      embed_dim=config.EMBED_DIM, **config.DB)
    VectorStoreIndex.from_documents(
        cap_docs, storage_context=StorageContext.from_defaults(vector_store=store))
    return len(images)


if __name__ == "__main__":
    print(index_images("data/attention.pdf"), "images indexees")
