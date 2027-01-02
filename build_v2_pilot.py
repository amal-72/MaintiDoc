"""Create an experimental, unreviewed cloze dataset from local PDF text.

The numeric answer is removed from the query. These examples are weak labels
for a pilot only and must never be counted as human-verified questions.
"""
import argparse
import hashlib
import json
import random
import re
from collections import deque
from pathlib import Path

import pymupdf

from train_reranker import split_for

VALUE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?\s*(?:°\s*C|°\s*F|kW|kV|Hz|rpm|bar|mm|"
                   r"hours?|minutes?|seconds?|volts?|amperes?|%)(?!\w)", re.I)
ENGLISH = re.compile(r"\b(?:the|and|of|to|for|is|in|must|should|with|be|if|by)\b", re.I)


def examples(path):
    seen = set()
    with pymupdf.open(path) as doc:
        for page in doc:
            text = " ".join(page.get_text().replace("-\n", "").split())
            for match in VALUE.finditer(text):
                start = max(0, match.start() - 160)
                end = min(len(text), match.end() + 150)
                before = text[start:match.start()]
                after = text[match.end():end]
                # Prefer a sentence boundary when it leaves useful context.
                boundary = max(before.rfind(". "), before.rfind("; "))
                if boundary >= 0:
                    before = before[boundary + 2:]
                boundary = after.find(". ")
                if boundary >= 0:
                    after = after[:boundary + 1]
                sentence = (before + match.group() + after).strip()
                if not 55 <= len(sentence) <= 350 or len(re.findall(r'[^\W\d_]{3,}', sentence)) < 8:
                    continue
                if len(before.split()) < 3 or len(list(VALUE.finditer(sentence))) != 1:
                    continue
                question = "What value replaces [VALUE] in this maintenance statement? " + (
                    before.lstrip() + "[VALUE]" + after)
                key = hashlib.sha256(sentence.casefold().encode()).hexdigest()
                if key in seen:
                    continue
                seen.add(key)
                yield {"id": key[:24], "source": path.name, "page": page.number + 1,
                       "question": question, "passage": sentence,
                       "answer": match.group(), "split": split_for(path.name),
                       "origin": "extractive_cloze", "review_status": "pending"}


def phrase_examples(path):
    """Additional English phrase clozes, with an exact answer in the PDF."""
    pattern = re.compile(
        r"\b(?:must be|should be|is used to|are used to|is defined as|consists of|"
        r"is equipped with|is fitted with|is connected to)\s+"
        r"([A-Za-z][A-Za-z-]*(?:[ ]+[A-Za-z][A-Za-z-]*){1,4})", re.I)
    with pymupdf.open(path) as doc:
        for page in doc:
            text = " ".join(page.get_text().split())
            for match in pattern.finditer(text):
                start, end = match.span(1)
                before = text[max(0, match.start() - 110):start]
                after = text[end:min(len(text), end + 90)]
                boundary = before.rfind(". ")
                if boundary >= 0:
                    before = before[boundary + 2:]
                boundary = after.find(". ")
                if boundary >= 0:
                    after = after[:boundary + 1]
                answer = text[start:end]
                passage = (before + answer + after).strip()
                if not 55 <= len(passage) <= 300 or len(ENGLISH.findall(passage)) < 4:
                    continue
                key = hashlib.sha256(passage.casefold().encode()).hexdigest()[:24]
                yield {"id": key, "source": path.name, "page": page.number + 1,
                       "question": "Which words replace [VALUE] in this maintenance statement? "
                                   + before.lstrip() + "[VALUE]" + after,
                       "passage": passage, "answer": answer, "split": split_for(path.name),
                       "origin": "extractive_phrase_cloze", "review_status": "pending"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--output", default="dataset/v2_pilote_extraction.jsonl")
    parser.add_argument("--count", type=int, default=1000)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("count must be positive")
    queues = deque()
    for path in sorted(Path(args.corpus).rglob("*.pdf")):
        rows = list(examples(path)) + list(phrase_examples(path))
        random.Random(path.name).shuffle(rows)
        if rows:
            queues.append(iter(rows))
    rows, seen = [], set()
    while queues and len(rows) < args.count:
        iterator = queues.popleft()
        try:
            row = next(iterator)
            queues.append(iterator)
            if row["id"] not in seen:
                rows.append(row)
                seen.add(row["id"])
        except StopIteration:
            pass
    if len(rows) < args.count:
        raise SystemExit(f"Only {len(rows)} suitable examples found.")
    output = Path(args.output)
    with output.open("x", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} experimental examples written to {output}")


if __name__ == "__main__":
    main()
