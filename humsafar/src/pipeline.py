"""End-to-end pipeline: classify -> match (shortlist) -> plan (full itinerary).

Run directly for a smoke test:  python src/pipeline.py
"""

import os
import sys
import json

# Allow running directly as `python src/pipeline.py` from the project root by
# ensuring the project root (parent of src/) is importable.
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Force UTF-8 console output so emoji/banners (e.g. from CrewAI) don't trip the
# default Windows cp1252 encoder.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from src.config import settings  # noqa: E402,F401 - loads .env and validates the key
from src.agents.classifier import classify_trip
from src.agents.llm_factory import build_fallback_itinerary
from src.rag.retriever import retrieve_destinations
from src.rag.loader import DESTINATIONS_DIR
from src.rag.store import PERSIST_DIR, build_store, load_store

# settings validates that the active provider's key is present on import.


def _budget_to_tier(budget) -> str:
    """Map a numeric/range budget to a Low / Mid / High tier.

    Heuristic in PKR per person for a domestic trip. Strings already naming a
    tier are passed through.
    """
    if isinstance(budget, str):
        s = budget.strip().capitalize()
        if s in {"Low", "Mid", "High"}:
            return s
        # Try to extract a number from a string/range like "30000" or "20k-40k".
        digits = "".join(ch for ch in budget if ch.isdigit())
        budget = int(digits) if digits else None

    try:
        value = float(budget)
    except (TypeError, ValueError):
        return "Mid"

    if value < 20000:
        return "Low"
    if value < 60000:
        return "Mid"
    return "High"


# Map free-text interests to destination type tags for interest-aware matching.
_INTEREST_KEYWORDS = {
    "Mountains": ["mountain", "hill", "alpine", "peak", "valley glacier", "snow"],
    "River": ["river", "stream"],
    "Lake": ["lake"],
    "Valley": ["valley"],
    "Forest": ["forest", "meadow", "nature", "jungle", "wood", "green"],
    "Historical": ["histor", "culture", "cultural", "heritage", "fort", "ruin", "museum", "archae", "ancient"],
    "Beach": ["beach", "coast", "sea", "ocean", "island", "shore", "port"],
}


def _interests_to_types(interests) -> list:
    """Derive destination type tags from free-text interests (best-effort)."""
    if isinstance(interests, (list, tuple)):
        text = " ".join(str(i) for i in interests).lower()
    else:
        text = str(interests or "").lower()
    types = []
    for tag, kws in _INTEREST_KEYWORDS.items():
        if any(kw in text for kw in kws):
            types.append(tag)
    return types


def _ensure_store():
    """Build the vector store if it doesn't exist yet, else load it."""
    if not os.path.isdir(PERSIST_DIR) or not os.listdir(PERSIST_DIR):
        build_store()
    else:
        load_store()


# Rough average driving speed (km/h) used to turn trip length into a feasible
# travel radius. Matches the figure used when seeding distances.
_AVG_SPEED_KMH = 50


def _timespan_to_max_km(time_span) -> int:
    """Convert the trip length into the furthest feasible one-way distance.

    A short trip can't include a destination that's hours away — you'd spend the
    whole trip in the car. We cap one-way travel so a sensible chunk of the trip
    is actually spent at the destination.
    """
    import re

    text = str(time_span or "").lower()
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return 100000  # no parseable length -> no extra constraint

    value = float(match.group(1))

    if "hour" in text:
        # Same-day trip: ~40% of the hours spent driving one way (~50 km/h),
        # floored at 50 km and capped at 240 km so it never exceeds a 1-day trip.
        return int(max(50, min(value * 20, 240)))
    if "day" in text:
        # A day trip reaches ~250 km; each extra day adds ~325 km of feasible
        # one-way travel (overnight stops / flights for long trips), up to the
        # length of the country (~2300 km) so week-long beach trips are reachable.
        return int(min(250 + (value - 1) * 325, 2300))
    return 100000


def run_match(user_input: dict) -> list:
    """Classify the trip, then return a 1-5 candidate destination shortlist."""
    classification = classify_trip(user_input)

    _ensure_store()

    interests = classification.get("normalized_interests") or user_input.get(
        "interests", ""
    )
    if isinstance(interests, (list, tuple)):
        interests = ", ".join(str(i) for i in interests)

    trip_type = classification.get("trip_type", "")
    query = f"{trip_type}: {interests}".strip(": ").strip()

    radius_km = int(user_input.get("radius_km", 500))
    budget_tier = _budget_to_tier(user_input.get("budget"))

    # Interest-aware type tags (so "beach" returns beaches, never mountains).
    types = _interests_to_types(
        classification.get("normalized_interests") or user_input.get("interests")
    )

    # Trip length caps how far we can sensibly go — take the tighter of the
    # user's distance radius and what the trip length actually allows.
    time_max_km = _timespan_to_max_km(user_input.get("time_span"))
    effective_radius = min(radius_km, time_max_km)

    print(
        f"[run_match] query='{query}' types={types} radius_km={radius_km} "
        f"time_max_km={time_max_km} effective_radius={effective_radius} "
        f"budget='{budget_tier}'"
    )
    candidates = retrieve_destinations(
        query, effective_radius, budget_tier, types=types
    )
    return candidates


def run_plan(selected_destination: str, user_input: dict) -> dict:
    """Re-classify (for trip shape) and build the full plan for a destination."""
    classification = classify_trip(user_input)
    try:
        from src.agents.crew import plan_trip

        plan = plan_trip(selected_destination, classification, user_input)
        if isinstance(plan, dict) and "error" not in plan:
            return plan
        print(f"[run_plan] Planning crew returned an error, using fallback plan: {plan}")
    except Exception as exc:  # noqa: BLE001 - fall back to a local plan
        print(f"[run_plan] Planning crew unavailable, using fallback plan: {exc}")
    return _build_fallback_plan(selected_destination, classification, user_input)


def _lookup_destination_record_local(name: str):
    """Return the matching destination JSON record without CrewAI dependencies."""
    target = (name or "").strip().lower()
    if not os.path.isdir(DESTINATIONS_DIR):
        return None
    for fname in os.listdir(DESTINATIONS_DIR):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(DESTINATIONS_DIR, fname)
        with open(path, encoding="utf-8") as fh:
            record = json.load(fh)
        if record.get("name", "").strip().lower() == target:
            return record
    return None



def _build_fallback_plan(selected_destination: str, classification: dict, user_input: dict) -> dict:
    """Build a usable local plan from the destination record only."""
    record = _lookup_destination_record_local(selected_destination)
    if record is None:
        return {
            "error": (
                f"Sorry, we couldn't find details for '{selected_destination}'. "
                "Please pick another destination."
            )
        }

    try:
        from src.tools.osrm_tool import route_between

        points = [settings.REFERENCE_CITY, record.get("name", "")]
        points.extend(record.get("key_locations", [])[:4])
        routing = route_between(points)
    except Exception as exc:  # noqa: BLE001
        print(f"[run_plan] Fallback routing unavailable: {exc}")
        routing = {
            "available": False,
            "reason": str(exc),
            "distance_km": None,
            "duration_hours": None,
            "legs": [],
            "directions": [],
        }

    return {
        "itinerary": build_fallback_itinerary(record, classification, user_input),
        "accommodation": record.get("hotels", []),
        "dining": record.get("restaurants", []),
        "key_locations": record.get("key_locations", []),
        "activities": record.get("activities", []),
        "essentials_checklist": record.get("essentials", []),
        "shopping_tips": record.get("shopping", []),
        "routing": routing,
    }


if __name__ == "__main__":
    sample_user = {
        "interests": "mountains, lakes, adventure",
        "budget": 30000,
        "radius_km": 350,
        "time_span": "3 days",
    }

    try:
        print("=" * 60)
        print("HUMSAFAR PIPELINE SMOKE TEST")
        print("=" * 60)

        # 1) Classification.
        classification = classify_trip(sample_user)

        # 2) Shortlist.
        shortlist = run_match(sample_user)
        print(f"\n[smoke] Shortlist count: {len(shortlist)}")
        for c in shortlist:
            print(f"  - {c['name']} ({', '.join(c['type'])}) | {c['budget_range']}")

        if not shortlist:
            raise RuntimeError("Shortlist was empty — cannot continue smoke test.")

        # 3) Auto-select first candidate and build the full plan.
        chosen = shortlist[0]["name"]
        print(f"\n[smoke] Auto-selected: {chosen}")
        plan = run_plan(chosen, sample_user)

        if "error" in plan:
            raise RuntimeError(plan["error"])

        print(f"\n[smoke] Plan section keys: {list(plan.keys())}")
        print(
            f"[smoke] Routing available: "
            f"{plan.get('routing', {}).get('available')}"
        )

        print("\nPipeline complete.")
    except Exception as exc:  # noqa: BLE001
        print(f"\n[pipeline] FAILED: {exc}")
