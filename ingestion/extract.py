import os
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    import fitz
from llama_index.core import Document
from llama_index.readers.file import PyMuPDFReader

# Pages contenant de vraies figures (specifique a ce PDF).
# None = toutes les pages (a utiliser pour d'autres documents).
FIGURE_PAGES = {3, 4}


def extract_pdf(path, img_dir="data/images", figure_pages=FIGURE_PAGES):
    os.makedirs(img_dir, exist_ok=True)
    doc = fitz.open(path)
    name = os.path.basename(path)
    texts, tables, images = [], [], []

    # 1) Texte : lu par LlamaIndex (un Document par page)
    pages = PyMuPDFReader().load_data(file_path=Path(path), metadata=True)
    for i, d in enumerate(pages, start=1):
        if not d.text.strip():
            continue
        try:
            p = int(d.metadata.get("source", i))
        except (TypeError, ValueError):
            p = i
        d.metadata = {"page": p, "type": "text", "source": name}
        texts.append(d)

    for page in doc:
        n = page.number + 1
        page_area = page.rect.get_area()

        # 2) Tableaux -> markdown (on ignore les fragments trop petits)
        try:
            for t in page.find_tables().tables:
                df = t.to_pandas()
                if df.shape[0] < 3 or df.shape[1] < 3:
                    continue
                tables.append(Document(
                    text=df.to_markdown(index=False),
                    metadata={"page": n, "type": "table", "source": name}))
        except Exception as e:
            print(f"[page {n}] tableaux ignores : {e}")

        if figure_pages is not None and n not in figure_pages:
            continue

        # 3a) Figures rendues depuis la page (haute resolution, 300 dpi)
        found = []
        for k, r in enumerate(page.cluster_drawings()):
            if r.width < 150 or r.height < 150:
                continue
            if r.get_area() > 0.85 * page_area:
                continue
            clip = fitz.Rect(r.x0 - 6, r.y0 - 6, r.x1 + 6, r.y1 + 6) & page.rect
            f = f"{img_dir}/p{n}_fig{k}.png"
            page.get_pixmap(clip=clip, dpi=300).save(f)
            found.append({"path": f, "page": n, "source": name})

        # 3b) Repli : images brutes, seulement si aucune figure rendue
        if not found:
            for j, img in enumerate(page.get_images(full=True)):
                pix = fitz.Pixmap(doc, img[0])
                if pix.width < 100 or pix.height < 100:
                    continue
                if pix.n - pix.alpha > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                f = f"{img_dir}/p{n}_img{j}.png"
                pix.save(f)
                found.append({"path": f, "page": n, "source": name})
        images += found

    return texts, tables, images
