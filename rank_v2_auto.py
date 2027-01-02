"""Rank automatically extracted V2 examples against local distractors.

This produces weak labels for experiments, never human-verified labels.
"""
import argparse
import json
import random
from pathlib import Path

import torch
from sentence_transformers import CrossEncoder

BASE = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


def read_rows(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8-sig").splitlines() if x.strip()]


def distractors(row, rows, rng, n=3):
    same = [r for r in rows if r["source"] == row["source"] and r["page"] != row["page"]]
    other = [r for r in rows if r["source"] != row["source"]]
    rng.shuffle(same)
    rng.shuffle(other)
    chosen, seen = [], {(row["source"], row["page"])}
    for candidate in same + other:
        key = (candidate["source"], candidate["page"])
        if key not in seen:
            seen.add(key)
            chosen.append(candidate)
        if len(chosen) == n:
            break
    return chosen


def assess(row, negatives, values, margin):
    if not negatives or len(values) != len(negatives) + 1:
        raise ValueError("A positive and at least one distractor are required")
    gap = float(values[0] - max(values[1:]))
    return dict(row, auto_accepted=gap >= margin, ranking_margin=gap,
                ranking_score=float(values[0]), distractor_ids=[r["id"] for r in negatives],
                review_status="automatic_crossencoder",
                ranking_model=BASE, minimum_margin=margin, human_verified=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="dataset/v2_auto_candidats_final.jsonl")
    parser.add_argument("--decisions", default="dataset/v2_auto_final_decisions.jsonl")
    parser.add_argument("--accepted", default="dataset/v2_auto_final_positifs.jsonl")
    parser.add_argument("--target", type=int, default=800)
    parser.add_argument("--margin", type=float, default=0.25)
    parser.add_argument("--batch", type=int, default=32)
    args = parser.parse_args()
    if args.target < 1 or args.batch < 1:
        parser.error("target and batch must be positive")
    paths = [Path(x).resolve() for x in (args.input, args.decisions, args.accepted)]
    if len(set(paths)) != 3:
        parser.error("input, decisions and accepted paths must differ")
    rows = read_rows(args.input)
    if len({r["id"] for r in rows}) != len(rows):
        raise SystemExit("Duplicate candidate IDs")
    torch.set_num_threads(min(4, torch.get_num_threads()))
    model = CrossEncoder(BASE, local_files_only=True, device="cpu", max_length=128)
    rng = random.Random(42)
    groups = [(r, distractors(r, rows, rng)) for r in rows]
    decisions = []
    for start in range(0, len(groups), args.batch):
        batch = groups[start:start + args.batch]
        pairs = [(r["question"], c["passage"]) for r, negatives in batch for c in [r, *negatives]]
        values = model.predict(pairs, batch_size=args.batch, activation_fn=torch.nn.Identity(),
                               show_progress_bar=False)
        offset = 0
        for row, negatives in batch:
            length = len(negatives) + 1
            decisions.append(assess(row, negatives, values[offset:offset + length], args.margin))
            offset += length
        print(f"{len(decisions)}/{len(rows)} evaluated", flush=True)
    accepted = [r for r in decisions if r["auto_accepted"]][:args.target]
    # Exclusive creation avoids overwriting previous decisions or human labels.
    for path, records in ((args.decisions, decisions), (args.accepted, accepted)):
        with Path(path).open("x", encoding="utf-8") as f:
            for row in records:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(accepted)} automatic positives saved from {len(decisions)} candidates.")
    if len(accepted) < args.target:
        raise SystemExit("Target not reached; inspect decisions before extending the corpus.")


if __name__ == "__main__":
    main()
