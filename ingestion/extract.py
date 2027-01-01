import os
import logging
from pathlib import Path

import pymupdf as fitz
from llama_index.core import Document
from llama_index.readers.file import PyMuPDFReader
from ingestion.catalogue import KEYS, doc_meta


def make_doc(text, meta):
    return Document(text=text, metadata=meta,
                    excluded_embed_metadata_keys=KEYS,
                    excluded_llm_metadata_keys=KEYS)


def ocr(page):
    try:
        language = os.getenv("MAINTIDOC_OCR_LANG", "fra+eng")
        tp = page.get_textpage_ocr(language=language, dpi=300, full=True)
        return page.get_text(textpage=tp)
    except Exception as e:
        logging.getLogger(__name__).warning(
            "OCR impossible page %s : %s", page.number + 1, e)
        return ""


def extract_pdf(path, img_dir="data/images", figure_pages=None):
    name = os.path.basename(path)
    extra = doc_meta(name)
    img_dir = f"{img_dir}/{Path(name).stem}"
    os.makedirs(img_dir, exist_ok=True)
    doc = fitz.open(path)
    texts, tables, images = [], [], []

    pages = PyMuPDFReader().load_data(file_path=Path(path), metadata=True)
    read = {i: d.text for i, d in enumerate(pages, start=1)}

    for page in doc:
        n = page.number + 1
        area = page.rect.get_area()
        base = {"page": n, "source": name, **extra}

        text = read.get(n, "")
        if len(text.strip()) < 30 and page.get_images():
            text = ocr(page) or text
        if text.strip():
            texts.append(make_doc(text, {**base, "type": "text"}))

        boxes = []
        try:
            for t in page.find_tables().tables:
                df = t.to_pandas()
                if df.shape[0] < 3 or df.shape[1] < 3:
                    continue
                boxes.append(fitz.Rect(t.bbox))
                tables.append(make_doc(df.to_markdown(index=False),
                                       {**base, "type": "table"}))
        except Exception as e:
            print(f"[page {n}] tableaux ignores : {e}")

        if figure_pages is not None and n not in figure_pages:
            continue

        def add(file):
            images.append({"path": file, "page": n, "source": name,
                           "meta": extra})

        found = False
        for k, r in enumerate(page.cluster_drawings()):
            if r.width < 150 or r.height < 150 or r.get_area() > 0.85 * area:
                continue
            if any(r.intersects(b) for b in boxes):
                continue
            clip = fitz.Rect(r.x0 - 6, r.y0 - 6, r.x1 + 6, r.y1 + 6) & page.rect
            f = f"{img_dir}/p{n}_fig{k}.png"
            page.get_pixmap(clip=clip, dpi=300).save(f)
            add(f)
            found = True

        if found:
            continue
        for j, img in enumerate(page.get_images(full=True)):
            if any(r.get_area() > 0.85 * area
                   for r in page.get_image_rects(img[0])):
                continue
            pix = fitz.Pixmap(doc, img[0])
            if pix.width < 100 or pix.height < 100:
                continue
            if pix.colorspace is None:
                continue
            if pix.colorspace.name not in ("DeviceGray", "DeviceRGB"):
                pix = fitz.Pixmap(fitz.csRGB, pix)
            f = f"{img_dir}/p{n}_img{j}.png"
            pix.save(f)
            add(f)

    return texts, tables, images

