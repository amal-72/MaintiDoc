"""Run the documentary assistant on benchmark questions, with resumable output."""
import argparse
import json
import os
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset/benchmark_documentaire.jsonl")
    parser.add_argument("--output", default="benchmark_reponses.jsonl")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.dataset).read_text(encoding="utf-8").splitlines() if line.strip()]
    output = Path(args.output)
    completed = set()
    if output.exists():
        for line in output.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if "answer" in row:
                completed.add((row["source"], row["page"]))
    os.environ.setdefault("MAINTIDOC_ROLE", "technicien")
    from agent.agent import ask

    count = 0
    with output.open("a", encoding="utf-8") as f:
        for row in rows:
            key = (row["source"], row["page"])
            if key in completed:
                continue
            if args.limit is not None and count >= args.limit:
                break
            start = time.monotonic()
            answer, pages, _, tools = ask(row["question"], thread_id=f"benchmark-{key}")
            expected = f"{row['source']} p.{row['page']}"
            result = {**row, "answer": answer, "pages": pages, "tools": tools,
                      "target_cited": expected in answer,
                      "seconds": round(time.monotonic() - start, 2)}
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
            f.flush()
            count += 1
            print(f"{count} processed", flush=True)


if __name__ == "__main__":
    main()
