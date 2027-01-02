"""Audit automatic V2 labels against source PDFs and document splits."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf


def words(text):
    return re.findall(r"\w+", text.replace("-\n", "").casefold())


def shingles(text, size=4):
    tokens = words(text)
    return {tuple(tokens[i:i + size]) for i in range(len(tokens) - size + 1)}


def audit(rows, root):
    paths = defaultdict(list)
    for path in root.rglob("*.pdf"):
        paths[path.name].append(path)
    pages, failures = {}, []
    for source in sorted({r["source"] for r in rows}):
        if len(paths[source]) != 1:
            continue
        with pymupdf.open(paths[source][0]) as doc:
            wanted = {int(r["page"]) for r in rows if r["source"] == source}
            for page in doc:
                if page.number + 1 in wanted:
                    pages[(source, page.number + 1)] = " " + " ".join(words(page.get_text())) + " "
    for r in rows:
        passage = " ".join(words(r["passage"]))
        page = pages.get((r["source"], int(r["page"])), "")
        if not passage or f" {passage} " not in page:
            failures.append(r["id"])
    source_splits = defaultdict(set)
    for r in rows:
        source_splits[r["source"]].add(r["split"])
    grams = [shingles(r["passage"]) for r in rows]
    index = defaultdict(list)
    near = []
    for i, group in enumerate(grams):
        candidates = set(j for gram in group for j in index[gram])
        for j in candidates:
            if rows[i]["split"] == rows[j]["split"]:
                continue
            union = group | grams[j]
            similarity = len(group & grams[j]) / len(union) if union else 0
            if similarity >= 0.75:
                near.append({"a": rows[j]["id"], "b": rows[i]["id"], "jaccard": round(similarity, 3)})
        for gram in group:
            index[gram].append(i)
    return {"count": len(rows), "sources": len(source_splits),
            "unique_questions": len({" ".join(words(r["question"])) for r in rows}),
            "unique_passages": len({" ".join(words(r["passage"])) for r in rows}),
            "split_counts": dict(Counter(r["split"] for r in rows)),
            "source_page_match_failures": failures,
            "sources_in_multiple_splits": [s for s, splits in source_splits.items() if len(splits) > 1],
            "cross_split_near_duplicates": near,
            "scope": "Mechanical source and overlap checks; not semantic or human verification"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="dataset/v2_auto_final_positifs.jsonl")
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--output", default="dataset/v2_auto_audit.json")
    args = parser.parse_args()
    rows = [json.loads(x) for x in Path(args.data).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    result = audit(rows, Path(args.corpus))
    with Path(args.output).open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(json.dumps({k: len(v) if isinstance(v, list) else v for k, v in result.items()}, indent=2))


if __name__ == "__main__":
    main()
