"""Reciprocal rank fusion for figure search results."""


def fuse_figures(*rankings, k=2, rank_constant=60):
    if k < 1 or rank_constant < 1:
        raise ValueError("k and rank_constant must be positive")
    results = {}
    for ranking in rankings:
        seen = set()
        for rank, figure in enumerate(ranking, 1):
            key = (figure["source"], str(figure["page"]), figure["path"])
            if key in seen:
                continue
            seen.add(key)
            if key not in results:
                results[key] = {**figure, "score": 0.0}
            results[key]["score"] += 1 / (rank_constant + rank)
            if not results[key].get("caption") and figure.get("caption"):
                results[key]["caption"] = figure["caption"]
    return sorted(results.values(), key=lambda r: r["score"], reverse=True)[:k]
