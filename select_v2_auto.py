"""Select unique automatically ranked V2 examples for a final experiment."""
import argparse
import json
from pathlib import Path

from audit_v2 import words


def select(rows, count):
    questions, passages, selected = set(), set(), []
    for row in rows:
        if row.get("auto_accepted") is not True:
            continue
        question = " ".join(words(row["question"]))
        passage = " ".join(words(row["passage"]))
        if not question or not passage or question in questions or passage in passages:
            continue
        questions.add(question)
        passages.add(passage)
        selected.append(row)
        if len(selected) == count:
            break
    return selected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="dataset/v2_auto_final_decisions.jsonl")
    parser.add_argument("--output", default="dataset/v2_auto_dedup_positifs.jsonl")
    parser.add_argument("--count", type=int, default=800)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("count must be positive")
    rows = [json.loads(x) for x in Path(args.input).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    selected = select(rows, args.count)
    if len(selected) != args.count:
        raise SystemExit(f"Only {len(selected)} unique examples available.")
    with Path(args.output).open("x", encoding="utf-8") as f:
        for row in selected:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(selected)} unique automatic examples saved.")


if __name__ == "__main__":
    main()
