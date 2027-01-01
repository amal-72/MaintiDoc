"""Extract references actually present in the model context."""
import re

REFERENCE = re.compile(r"\[doc:([^\]\n]+)\]\[p\.(\d+)\]")


def context_passages(context):
    matches = list(REFERENCE.finditer(context))
    passages = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(context)
        key = (match.group(1), int(match.group(2)))
        passage = context[match.end():end].strip()
        if passage and key not in passages:
            passages[key] = passage
    return passages


def cited_passages(answer, context):
    available = context_passages(context)
    keys = dict.fromkeys((m.group(1), int(m.group(2))) for m in REFERENCE.finditer(answer))
    return [{"source": source, "page": page, "passage": available[(source, page)]}
            for source, page in keys if (source, page) in available]


def display_passage(text):
    if text.startswith("image:") and "Description:" in text:
        return text.split("Description:", 1)[1].strip()
    return text


def format_sources(citations):
    return "\n".join(f"- {c['source']} p.{c['page']} : {display_passage(c['passage'])[:240]}"
                     for c in citations)


def normalize_inline_references(text, references):
    """Render model-produced markers only when they match selected references."""
    known = {(r.source, r.page) for r in references}
    pattern = r"\[doc\s*:\s*([^\]]+)\]\s*\[p\.\s*(\d+)\]"
    def replace(match):
        source = "".join(match.group(1).split())
        page = int(match.group(2))
        return f"{source} p.{page}" if (source, page) in known else ""
    return re.sub(pattern, replace, text)
