"""Query the destination vector store and filter by interest, radius, budget."""

import json
import os

from src.rag.store import PERSIST_DIR, load_store

# Budget tiers ordered so we can allow "this tier or cheaper" matching.
_BUDGET_ORDER = {"Low": 0, "Mid": 1, "High": 2}

# Cache the store so repeated retrievals don't reload every call.
_STORE = None


def _get_store():
    global _STORE
    if _STORE is None:
        _STORE = load_store()
    return _STORE


def _budget_allowed(candidate_budget: str, requested_budget: str) -> bool:
    """Allow a candidate whose tier is at or below the requested tier."""
    if not requested_budget or requested_budget not in _BUDGET_ORDER:
        return True
    cand = _BUDGET_ORDER.get(candidate_budget)
    if cand is None:
        return True
    return cand <= _BUDGET_ORDER[requested_budget]


def _to_candidate(doc) -> dict:
    """Turn a retrieved document into a shortlist candidate dict."""
    meta = doc.metadata or {}
    try:
        type_tags = json.loads(meta.get("type", "[]"))
    except (json.JSONDecodeError, TypeError):
        type_tags = []
    return {
        "name": meta.get("name", ""),
        "type": type_tags,
        "distance_km": meta.get("distance_km", -1),
        "drive_time": meta.get("drive_time", ""),
        "budget_range": meta.get("budget_range", ""),
        "description": doc.page_content,
    }


def _within_radius(c: dict, radius_km: int) -> bool:
    d = c["distance_km"]
    return not (d is not None and d >= 0 and d > radius_km)


def _type_matches(c: dict, types) -> bool:
    """True if the candidate shares any requested type tag (or no types asked)."""
    if not types:
        return True
    return bool(set(c["type"]) & set(types))


def retrieve_destinations(
    query: str, radius_km: int, budget: str, k: int = 5, types=None
) -> list:
    """Interest-aware semantic search, filtered by radius and budget.

    ``types`` is an optional list of destination type tags derived from the
    user's interests (e.g. ['Beach']). When provided, results that match the
    interest are strongly preferred — so picking "beach" never returns mountains.

    Returns between 1 and 5 candidates ordered by semantic relevance.
    """
    if not os.path.isdir(PERSIST_DIR):
        raise FileNotFoundError(
            f"Vector store not found at {PERSIST_DIR}. Run build_store() first."
        )

    store = _get_store()
    # Pull the full pool (semantic order) so tiered filtering has everything.
    raw = store.similarity_search(query, k=max(k * 4, 20))
    pool = [_to_candidate(doc) for doc in raw]

    budget_ok = [c for c in pool if _budget_allowed(c["budget_range"], budget)]

    # Tiered selection (each tier preserves semantic relevance order):
    #   1. interest match + within radius + budget  (ideal)
    #   2. interest match + budget (relax radius)    (e.g. beaches that are far)
    #   3. within radius + budget (relax interest)   (nothing of that type nearby)
    #   4. budget only                               (last resort)
    tier1 = [c for c in budget_ok if _type_matches(c, types) and _within_radius(c, radius_km)]
    tier2 = [c for c in budget_ok if _type_matches(c, types)]
    tier3 = [c for c in budget_ok if _within_radius(c, radius_km)]

    if tier1:
        chosen = tier1
    elif tier2:
        # No interest-matching place within range -> nearest matching ones first.
        chosen = sorted(
            tier2,
            key=lambda c: c["distance_km"] if c["distance_km"] >= 0 else float("inf"),
        )
    elif tier3:
        chosen = tier3
    elif budget_ok:
        chosen = sorted(
            budget_ok,
            key=lambda c: c["distance_km"] if c["distance_km"] >= 0 else float("inf"),
        )
    else:
        chosen = pool  # ignore even budget if absolutely nothing matched

    candidates = chosen[: min(k, 5)]
    print(f"Returned {len(candidates)} candidate destinations.")
    return candidates
