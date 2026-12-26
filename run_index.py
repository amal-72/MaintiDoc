import sys
from ingestion.pipeline import ingest

path = sys.argv[1] if len(sys.argv) > 1 else "data/attention.pdf"
print(ingest(path))
