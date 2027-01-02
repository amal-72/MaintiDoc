"""Prepare and train a cross-encoder from human-verified questions."""
import argparse
import hashlib
import json
import random
from pathlib import Path


def split_for(source):
    bucket = int(hashlib.sha256(source.encode()).hexdigest()[:8], 16) % 100
    return "train" if bucket < 70 else "val" if bucket < 85 else "test"


def make_pairs(rows):
    rng = random.Random(42)
    splits = {name: [] for name in ("train", "val", "test")}
    for split in splits:
        subset = [r for r in rows if split_for(r["source"]) == split]
        for row in subset:
            negatives = [other for other in subset if other["source"] != row["source"]]
            if not negatives:
                continue
            other = rng.choice(negatives)
            splits[split].append({"query": row["question"], "passage": row["passage"], "label": 1.0})
            splits[split].append({"query": row["question"], "passage": other["passage"], "label": 0.0})
    return splits


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="dataset/verifies.jsonl")
    parser.add_argument("--output", default="models/reranker-v1")
    parser.add_argument("--base", default="cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.data).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    rows = list({r["id"]: r for r in rows if r.get("ok") is True}.values())
    pairs = make_pairs(rows)
    print(f"{len(rows)} human-verified positive questions")
    print({k: len(v) for k, v in pairs.items()})
    if not args.train:
        print("Preparation only. Use --train to start training.")
        return
    if len(rows) < 800 or any(not part for part in pairs.values()):
        raise SystemExit("At least 800 verified questions and nonempty document splits are required.")
    output = Path(args.output)
    if output.exists():
        raise SystemExit("Output already exists. Choose a new version directory.")

    from datasets import Dataset
    from sentence_transformers import CrossEncoder
    from sentence_transformers.cross_encoder import CrossEncoderTrainer, CrossEncoderTrainingArguments
    from sentence_transformers.cross_encoder.losses import BinaryCrossEntropyLoss

    model = CrossEncoder(args.base, num_labels=1, max_length=512)
    training = CrossEncoderTrainingArguments(
        output_dir=str(output), num_train_epochs=1, per_device_train_batch_size=8,
        per_device_eval_batch_size=8, learning_rate=2e-5, seed=42,
        eval_strategy="epoch", save_strategy="no", report_to=[],
    )
    trainer = CrossEncoderTrainer(
        model=model, args=training, train_dataset=Dataset.from_list(pairs["train"]),
        eval_dataset=Dataset.from_list(pairs["val"]), loss=BinaryCrossEntropyLoss(model),
    )
    trainer.train()
    model.save_pretrained(str(output))
    print(f"Model saved to {output}. Evaluate on the held-out test documents before use.")


if __name__ == "__main__":
    main()
