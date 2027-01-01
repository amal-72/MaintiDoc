"""Document-page ranking metrics for binary relevance."""
import math


def unique_pages(passages):
    """Keep the first occurrence of each document-page pair."""
    seen = set()
    result = []
    for passage in passages:
        key = (passage["source"], str(passage["page"]))
        if key not in seen:
            seen.add(key)
            result.append(passage)
    return result


def ranking_scores(ranked, relevant, ndcg_k=5, mrr_k=10):
    """Score a ranked list of page keys against a set of relevant page keys."""
    if ndcg_k < 1 or mrr_k < 1:
        raise ValueError("Cutoffs must be positive")
    relevant = set(relevant)
    if not relevant:
        raise ValueError("At least one relevant page is required")
    ranked = list(dict.fromkeys(ranked))
    dcg = sum(1 / math.log2(i + 1) for i, key in enumerate(ranked[:ndcg_k], 1)
              if key in relevant)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(relevant), ndcg_k) + 1))
    rank = next((i for i, key in enumerate(ranked[:mrr_k], 1) if key in relevant), None)
    return dcg / ideal, 1 / rank if rank else 0.0


def page_keys(passages):
    return [(p["source"], str(p["page"])) for p in unique_pages(passages)]
