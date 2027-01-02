"""Train and evaluate a weakly supervised V2 pilot entirely from local files.

This is an experiment, not the human-verified reranker required for V2.
"""
import argparse
import json
import random
import re
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from retrieval.ranking_metrics import ranking_scores

BASE = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


def load_rows(path):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate example IDs")
    return rows


def make_candidates(row, pool, rng, size):
    same = [r for r in pool if r["source"] == row["source"] and r["page"] != row["page"]]
    other = [r for r in pool if r["source"] != row["source"]]
    rng.shuffle(same)
    rng.shuffle(other)
    chosen = same[:size // 2]
    chosen += other[:max(0, size - 1 - len(chosen))]
    candidates = [row] + chosen
    rng.shuffle(candidates)
    return candidates


def tokens(text):
    return set(re.findall(r"\w+", text.lower())) - {"what", "which", "value", "words", "replace", "maintenance", "statement"}


def lexical(query, passage):
    a, b = tokens(query), tokens(passage)
    return len(a & b) / max(len(a | b), 1)


def scores(model, tokenizer, pairs, batch_size):
    model.eval()
    result = []
    with torch.inference_mode():
        for i in range(0, len(pairs), batch_size):
            chunk = pairs[i:i + batch_size]
            inputs = tokenizer([x[0] for x in chunk], [x[1] for x in chunk],
                               padding=True, truncation=True, max_length=128, return_tensors="pt")
            result.extend(model(**inputs).logits.reshape(-1).tolist())
    return result


def evaluate(models, tokenizer, rows, batch_size):
    rng = random.Random(123)
    groups = [(r, make_candidates(r, rows, rng, 10)) for r in rows]
    totals = {name: [0.0, 0.0] for name in ["lexical", *models]}
    for row, candidates in groups:
        target = (row["source"], str(row["page"]))
        ranked = sorted(candidates, key=lambda r: lexical(row["question"], r["passage"]), reverse=True)
        keys = [(r["source"], str(r["page"])) for r in ranked]
        ndcg, mrr = ranking_scores(keys, {target})
        totals["lexical"][0] += ndcg
        totals["lexical"][1] += mrr
    flat = [(r["question"], c["passage"]) for r, candidates in groups for c in candidates]
    for name, model in models.items():
        predictions = scores(model, tokenizer, flat, batch_size)
        offset = 0
        for row, candidates in groups:
            values = predictions[offset:offset + len(candidates)]
            offset += len(candidates)
            order = sorted(range(len(candidates)), key=lambda i: values[i], reverse=True)
            keys = [(candidates[i]["source"], str(candidates[i]["page"])) for i in order]
            ndcg, mrr = ranking_scores(keys, {(row["source"], str(row["page"]))})
            totals[name][0] += ndcg
            totals[name][1] += mrr
    return {name: {"ndcg_at_5": a / len(rows), "mrr_at_10": b / len(rows)}
            for name, (a, b) in totals.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="dataset/v2_pilote_extraction.jsonl")
    parser.add_argument("--output", default="models/reranker-v2-pilote")
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--automatic", action="store_true", help="Require automatic crossencoder labels")
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise SystemExit("Output already exists. Choose a new directory.")
    torch.set_num_threads(min(4, torch.get_num_threads()))
    torch.manual_seed(42)
    rng = random.Random(42)
    rows = load_rows(args.data)
    if args.automatic and any(r.get("review_status") != "automatic_crossencoder" or
                              r.get("auto_accepted") is not True for r in rows):
        raise SystemExit("Expected automatically accepted crossencoder labels.")
    splits = {name: [r for r in rows if r["split"] == name] for name in ("train", "val", "test")}
    if not all(splits.values()):
        raise SystemExit("All document splits must be nonempty.")
    train = []
    for row in splits["train"]:
        candidates = make_candidates(row, splits["train"], rng, 4)
        for candidate in candidates:
            train.append((row["question"], candidate["passage"], float(candidate["id"] == row["id"])))
    rng.shuffle(train)
    tokenizer = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(BASE, local_files_only=True)
    initial = AutoModelForSequenceClassification.from_pretrained(BASE, local_files_only=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5)
    model.train()
    loss_fn = torch.nn.BCEWithLogitsLoss()
    loss_sum = 0.0
    for i in range(0, len(train), args.batch):
        batch = train[i:i + args.batch]
        inputs = tokenizer([x[0] for x in batch], [x[1] for x in batch], padding=True,
                           truncation=True, max_length=128, return_tensors="pt")
        labels = torch.tensor([x[2] for x in batch])
        optimizer.zero_grad()
        loss = loss_fn(model(**inputs).logits.reshape(-1), labels)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        loss_sum += loss.item() * len(batch)
        if (i // args.batch + 1) % 25 == 0:
            print(f"Training {i + len(batch)}/{len(train)}", flush=True)
    print("Evaluating held-out documents", flush=True)
    metrics = evaluate({"initial": initial, "adapted": model}, tokenizer, splits["test"], args.batch)
    report = { "scope": ("automatic rule-extracted QA, weak labels, controlled candidate pools"
                      if args.automatic else "experimental extractive cloze, weak labels, controlled candidate pools"),
              "base": BASE, "seed": 42, "epochs": 1, "max_length": 128,
              "split_counts": {k: len(v) for k, v in splits.items()},
              "training_pairs": len(train), "mean_training_loss": loss_sum / len(train),
              "test_metrics": metrics}
    output.mkdir(parents=True)
    model.save_pretrained(output)
    tokenizer.save_pretrained(output)
    (output / "pilot_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
