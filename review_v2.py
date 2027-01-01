"""Review generated V2 examples interactively. Only a person can set a label."""
import argparse
import json
from pathlib import Path


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="dataset/v2_essai_relecture.jsonl")
    parser.add_argument("--output", default="dataset/v2_verifies.jsonl")
    args = parser.parse_args()
    output = Path(args.output)
    reviewed = {r["id"] for r in read_rows(output)} if output.exists() else set()
    rows = read_rows(args.input)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as f:
        for row in rows:
            if row["id"] in reviewed:
                continue
            print("\n" + "-" * 60)
            print(f'{row["source"]} — page {row["page"]}')
            print("QUESTION", row["question"])
            print("PASSAGE", row["passage"])
            if row.get("evidence") or row.get("answer"):
                print("REPERE", row.get("evidence") or row.get("answer"))
            while True:
                choice = input("Réponse justifiée par le passage ? o=oui n=non s=passer q=quitter ").strip().lower()
                if choice in {"o", "n", "s", "q"}:
                    break
            if choice == "q":
                break
            if choice == "s":
                continue
            record = dict(row, ok=choice == "o", review_status="human_reviewed")
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            reviewed.add(row["id"])


if __name__ == "__main__":
    main()
