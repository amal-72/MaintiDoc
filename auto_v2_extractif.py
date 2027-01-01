"""Build and rank automatically labeled V2 examples from explicit PDF statements.

Labels are weak, machine-generated labels, not human verification.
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

STATEMENT = re.compile(
    r"^(The|A|An) ([A-Za-z][A-Za-z-]*(?: [A-Za-z][A-Za-z-]*){0,8}?) "
    r"(must|shall|should|may|can|will|is|are|requires?|contains?|includes?)\b(.+)$", re.I)
COMMON = re.compile(r"\b(?:the|and|of|to|for|is|in|must|should|with|be|if|by|at)\b", re.I)
BAD = re.compile(r"\b(?:figure|fig|table|chapter|section|page|copyright|www|http)\b", re.I)


def extract_page(text, source, page):
    text = re.sub(r"\n(?=\s*(?:The|A|An)\s)", ". ", text.replace("-\n", ""))
    text = " ".join(text.split())
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    seen = set()
    for sentence in sentences:
        if not 45 <= len(sentence) <= 320 or len(COMMON.findall(sentence)) < 4:
            continue
        match = STATEMENT.match(sentence)
        if not match:
            continue
        article, subject, verb, rest = match.groups()
        if BAD.search(subject) or (len(subject.split()) < 2 and len(subject) < 7) or len(rest.split()) < 4:
            continue
        if not sentence.endswith((".", "!", ";")) or any(c in subject for c in "0123456789"):
            continue
        if re.search(r"\b(?:these|those|this|below|above|following|such)\b", subject, re.I):
            continue
        subject = article.lower() + " " + subject
        if subject.casefold() in seen:
            continue
        seen.add(subject.casefold())
        key = hashlib.sha256(f"{source}:{page}:{sentence}".casefold().encode()).hexdigest()[:24]
        yield {"id": key, "source": source, "page": page,
               "question": f"What does the manual specify about {subject}?",
               "passage": sentence, "evidence": sentence, "split": split_for(source),
               "origin": "rule_extracted", "review_status": "automatic"}


    for sentence in sentences:
        if not 45 <= len(sentence) <= 320 or len(COMMON.findall(sentence)) < 4:
            continue
        question = None
        conditional = re.match(r"^(If|When) ([^,]{12,130}), (.{15,})$", sentence, re.I)
        if conditional:
            word, condition, action = conditional.groups()
            if len(condition.split()) >= 3 and len(action.split()) >= 4:
                question = (f"What does the manual say {word.lower()} {condition}?" if word.lower() in ("if", "when")
                            else f"What should be done {word.lower()} {condition}?" if word.lower() == "to"
                            else f"What does the manual specify for {condition}?")
        if question is None:
            imperative = re.match(
                r"^(Check|Inspect|Clean|Replace|Measure|Remove|Install|Tighten) "
                r"(.{3,90}?) (before|after|during|when|if) (.{8,120})[.!]$", sentence, re.I)
            if imperative:
                verb, obj, when, condition = imperative.groups()
                participles = {"check": "checked", "inspect": "inspected", "clean": "cleaned",
                               "replace": "replaced", "measure": "measured", "remove": "removed",
                               "install": "installed", "tighten": "tightened"}
                question = f"What should be {participles[verb.lower()]} {when.lower()} {condition}?"
        if question is None:
            purpose = re.match(r"^(For|To) ([^,]{12,110}), (.{15,})$", sentence, re.I)
            if purpose:
                word, condition, action = purpose.groups()
                question = (f"What should be done to {condition}?" if word.lower() == "to"
                            else f"What does the manual specify for {condition}?")
        if question is None:
            passive = re.match(
                r"^(The|A|An) ([A-Za-z][A-Za-z -]{3,65}?) (must|should|shall) be "
                r"([A-Za-z]+(?:ed|en|t)) (before|after|by|with|on|in|at|to) (.{8,120})[.!]$", sentence, re.I)
            if passive:
                article, subject, modal, verb, prep, detail = passive.groups()
                if not BAD.search(subject) and not re.search(r"\b(?:these|those|this|below|above|following)\b", subject, re.I):
                    wh = ("When" if prep.lower() in ("before", "after") else
                          "How" if prep.lower() in ("by", "with") else "Where")
                    question = f"{wh} {modal.lower()} {article.lower()} {subject} be {verb}?"
        if not question:
            continue
        key = hashlib.sha256(f"{source}:{page}:{sentence}".casefold().encode()).hexdigest()[:24]
        yield {"id": key, "source": source, "page": page, "question": question,
               "passage": sentence, "evidence": sentence, "split": split_for(source),
               "origin": "rule_conditional", "review_status": "automatic"}


def candidates(root):
    queues = deque()
    for path in sorted(root.rglob("*.pdf")):
        rows = []
        with pymupdf.open(path) as doc:
            for page in doc:
                rows.extend(extract_page(page.get_text(), path.name, page.number + 1))
        random.Random(path.name).shuffle(rows)
        if rows:
            queues.append(iter(rows))
    seen, seen_passages = set(), set()
    while queues:
        queue = queues.popleft()
        try:
            row = next(queue)
            queues.append(queue)
            key = row["question"].casefold()
            passage = " ".join(row["passage"].casefold().split())
            if key not in seen and passage not in seen_passages:
                seen.add(key)
                seen_passages.add(passage)
                yield row
        except StopIteration:
            pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--output", default="dataset/v2_auto_candidats_final.jsonl")
    parser.add_argument("--count", type=int, default=912)
    args = parser.parse_args()
    rows = []
    for row in candidates(Path(args.corpus)):
        rows.append(row)
        if len(rows) >= args.count:
            break
    with Path(args.output).open("x", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} source-grounded candidates written.")
    if len(rows) < args.count:
        print("Corpus contains fewer matching statements than requested.")


if __name__ == "__main__":
    main()
