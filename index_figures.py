import glob, hashlib, os
import pymupdf
from PIL import Image
from sentence_transformers import SentenceTransformer
from llama_index.core.schema import TextNode
import config
from store import get_store, payloads
from ingestion.extract import extract_pdf

clip = SentenceTransformer(config.CLIP_MODEL)
store = get_store("images")
done = {p["source"] for p in payloads("images")}

for path in sorted(glob.glob("data/corpus/*/*.pdf")):
    name = os.path.basename(path)
    if name in done:
        continue
    images = extract_pdf(path)[2]
    doc = pymupdf.open(path)
    seen, nodes = set(), []
    for im in images:
        with open(im["path"], "rb") as f:
            digest = hashlib.md5(f.read()).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        vec = clip.encode(Image.open(im["path"]).convert("RGB")).tolist()
        text = " ".join(doc[im["page"] - 1].get_text().split())[:300]
        meta = {"page": im["page"], "image_path": im["path"],
                "source": name, "type": "image", **im["meta"]}
        nodes.append(TextNode(text=text or "figure", embedding=vec, metadata=meta))
    if nodes:
        store.add(nodes)
    print(len(nodes), name, flush=True)
