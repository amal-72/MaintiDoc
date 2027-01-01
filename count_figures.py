import glob
from ingestion.extract import extract_pdf

total = 0
for path in sorted(glob.glob("data/corpus/*/*.pdf")):
    n = len(extract_pdf(path)[2])
    total += n
    print(n, path, flush=True)
print(total, "figures")
