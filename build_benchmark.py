"""Build an extractive retrieval smoke benchmark from the local PDF corpus."""
import argparse
import json
import re
from collections import deque
from pathlib import Path

import pymupdf


def candidates(path):
    with pymupdf.open(path) as doc:
        for page in doc:
            lines = [" ".join(block[4].split()) for block in page.get_text("blocks")]
            for line in lines:
                words = re.findall(r"[\wÀ-ÿ'-]+", line)
                if len(words) >= 12 and "http" not in line.lower():
                    yield {"question": "Find the passage containing: " + " ".join(words[:16]),
                           "source": path.name, "page": page.number + 1,
                           "kind": "extractive_retrieval"}
                    break


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--count", type=int, default=150)
    parser.add_argument("--output", default="dataset/benchmark_documentaire.jsonl")
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    queues = deque(iter(candidates(p)) for p in sorted(Path(args.corpus).rglob("*.pdf")))
    rows = []
    while queues and len(rows) < args.count:
        iterator = queues.popleft()
        try:
            rows.append(next(iterator))
            queues.append(iterator)
        except StopIteration:
            pass
    if len(rows) < args.count:
        raise SystemExit(f"Only {len(rows)} usable pages found.")
    with open(args.output, "x", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} extractive scenarios written to {args.output}")


if __name__ == "__main__":
    main()

