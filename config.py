import os
DB = dict(host="localhost", port=5433, user="maintidoc",
          password="maintidoc", database="maintidoc")

EMBED_MODEL = "BAAI/bge-m3"   # texte, dim 1024
EMBED_DIM = 1024
CLIP_MODEL = "clip-ViT-B-32"  # images, dim 512
CLIP_DIM = 512
LLM_MODEL = os.getenv("MAINTIDOC_LLM_MODEL", "qwen2.5:3b")
VLM_MODEL = os.getenv("MAINTIDOC_VLM_MODEL", "qwen2.5vl:3b")

QDRANT_URL = os.getenv("QDRANT_URL", "http://127.0.0.1:6333")

CLIP_TEXT_MODEL = "sentence-transformers/clip-ViT-B-32-multilingual-v1"


OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://localhost:11434")
