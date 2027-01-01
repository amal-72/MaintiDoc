"""Evaluate the initial reranker on judged questions at document-page level."""
import argparse
import json
import os
from pathlib import Path

from retrieval.ranking_metrics import page_keys, ranking_scores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset/juges.jsonl")
    parser.add_argument("--output", help="Optional path for the Markdown report")
    parser.add_argument("--candidate", help="Path to an adapted reranker")
    parser.add_argument("--split", choices=("train", "val", "test"))
    args = parser.parse_args()
    with open(args.dataset, encoding="utf-8-sig") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    rows = [row for row in rows if row.get("ok") is True]
    if args.split:
        from train_reranker import split_for
        rows = [r for r in rows if split_for(r["source"]) == args.split]
    if not rows:
        raise SystemExit("Aucune question retenue.")

    os.environ.setdefault("MAINTIDOC_ROLE", "technicien")
    from retrieval.search import retrieve_dense
    from retrieval.rerank import DEFAULT, rerank

    totals = {"Sans reranker": [0.0, 0.0], "Reranker initial": [0.0, 0.0]}
    models = [("Sans reranker", "none"), ("Reranker initial", DEFAULT)]
    if args.candidate:
        models.append(("Reranker adapte", args.candidate))
        totals["Reranker adapte"] = [0.0, 0.0]
    found = 0
    for row in rows:
        gold = (row["source"], str(row["page"]))
        dense = retrieve_dense(row["question"], k=20)
        found += gold in page_keys(dense)
        previous = os.environ.get("RERANKER")
        try:
            for label, model in models:
                os.environ["RERANKER"] = model
                ranked = page_keys(rerank(row["question"], dense, len(dense)))
                ndcg, mrr = ranking_scores(ranked, {gold})
                totals[label][0] += ndcg
                totals[label][1] += mrr
        finally:
            if previous is None:
                os.environ.pop("RERANKER", None)
            else:
                os.environ["RERANKER"] = previous

    n = len(rows)
    lines = ["# Evaluation du reranker (indicative)", "",
             f"{n} questions retenues ; page cible dans les 20 passages : {found}/{n}.", "",
             "| Configuration | nDCG@5 | MRR@10 |", "|---|---|---|"]
    lines += [f"| {label} | {a/n:.3f} | {b/n:.3f} |" for label, (a, b) in totals.items()]
    lines += ["", "Classement par document et page, doublons regroupes.",
              "Une page cible par question. Taille et origine du jeu de donnees a considerer."]
    report = "\n".join(lines) + "\n"
    print(report)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()


