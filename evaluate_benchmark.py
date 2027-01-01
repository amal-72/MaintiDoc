"""Evaluate page retrieval on an extractive benchmark; no generation is scored."""
import argparse
import json
import os
from pathlib import Path

from retrieval.ranking_metrics import page_keys, ranking_scores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset/benchmark_documentaire.jsonl")
    parser.add_argument("--output")
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.dataset).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise SystemExit("Empty benchmark")
    os.environ.setdefault("MAINTIDOC_ROLE", "technicien")
    from retrieval.search import retrieve_dense
    from retrieval.rerank import rerank

    totals = {"dense": [0.0, 0.0], "reranked": [0.0, 0.0]}
    for i, row in enumerate(rows, 1):
        passages = retrieve_dense(row["question"], k=20)
        for name, result in (("dense", passages), ("reranked", rerank(row["question"], passages, len(passages)))):
            scores = ranking_scores(page_keys(result), {(row["source"], str(row["page"]))})
            totals[name][0] += scores[0]
            totals[name][1] += scores[1]
        print(f"{i}/{len(rows)}", flush=True)
    report = {"count": len(rows), "scope": "extractive page retrieval only",
              "metrics": {name: {"ndcg_at_5": a / len(rows), "mrr_at_10": b / len(rows)}
                          for name, (a, b) in totals.items()}}
    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)
    if args.output:
        with open(args.output, "x", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()



