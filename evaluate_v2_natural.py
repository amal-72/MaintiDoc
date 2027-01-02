"""Compare local pilot models on a small, assistant-reviewed natural-question smoke test."""
import argparse
import json
import random
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from train_v2_pilot import BASE, lexical, scores
from retrieval.ranking_metrics import ranking_scores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", default="dataset/v2_test_questions.jsonl")
    parser.add_argument("--reviews", default="dataset/v2_test_reviews.jsonl")
    parser.add_argument("--model", default="models/reranker-v2-pilote")
    parser.add_argument("--output", default="dataset/v2_test_metrics.json")
    args = parser.parse_args()
    torch.set_num_threads(min(4, torch.get_num_threads()))
    rows = [json.loads(x) for x in Path(args.questions).read_text(encoding="utf-8").splitlines() if x.strip()]
    reviews = {r["id"]: r for r in (json.loads(x) for x in Path(args.reviews).read_text(encoding="utf-8").splitlines() if x.strip())}
    accepted = [r for r in rows if reviews.get(r["id"], {}).get("ok") is True]
    if not accepted:
        raise SystemExit("No accepted questions.")
    rng = random.Random(123)
    groups = []
    for row in accepted:
        same = [r for r in rows if r["source"] == row["source"] and r["page"] != row["page"]]
        other = [r for r in rows if r["source"] != row["source"]]
        rng.shuffle(same)
        rng.shuffle(other)
        candidates, pages = [row], {(row["source"], row["page"])}
        for candidate in same + other:
            key = (candidate["source"], candidate["page"])
            if key not in pages and len(candidates) < 10:
                candidates.append(candidate)
                pages.add(key)
        rng.shuffle(candidates)
        groups.append((row, candidates))
    tokenizer = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
    models = {name: AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True)
              for name, path in (("initial", BASE), ("adapted", args.model))}
    totals = {name: [0.0, 0.0] for name in ("lexical", *models)}
    flat = [(r["question"], c["passage"]) for r, candidates in groups for c in candidates]
    predictions = {name: scores(model, tokenizer, flat, 16) for name, model in models.items()}
    offset = 0
    for row, candidates in groups:
        rankers = {"lexical": [lexical(row["question"], c["passage"]) for c in candidates]}
        for name in models:
            rankers[name] = predictions[name][offset:offset + len(candidates)]
        offset += len(candidates)
        for name, values in rankers.items():
            order = sorted(range(len(candidates)), key=lambda i: values[i], reverse=True)
            keys = [(candidates[i]["source"], str(candidates[i]["page"])) for i in order]
            a, b = ranking_scores(keys, {(row["source"], str(row["page"]))})
            totals[name][0] += a
            totals[name][1] += b
    result = {"scope": "small assistant-reviewed natural questions, controlled pools, not human validation",
              "accepted": len(accepted), "generated": len(rows),
              "pool_sizes": [len(c) for _, c in groups],
              "metrics": {name: {"ndcg_at_5": a / len(accepted), "mrr_at_10": b / len(accepted)}
                          for name, (a, b) in totals.items()}}
    with Path(args.output).open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
