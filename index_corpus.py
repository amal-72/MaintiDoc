import glob, os
from ingestion.pipeline import _purge
from ingestion.index_text import index_text

for path in sorted(glob.glob("data/corpus/*/*.pdf")):
    print("==>", path, flush=True)
    _purge(os.path.basename(path))
    print("pages, tableaux :", index_text(path), flush=True)
