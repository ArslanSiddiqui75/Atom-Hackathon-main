"""Trip classification step (FR-2).

Takes the raw user input and asks an LLM to classify the trip into a structured
shape (trip type, scope, time unit, normalized interests) that downstream agents
use to plan.
"""

import json
import re

from src.agents.llm_factory import chat_complete


_SYSTEM_PROMPT = (
    "You are a domestic-travel trip classifier. Based on the parameters, return "
    "ONLY a raw JSON object with no markdown and no explanation, using exactly "
    "these keys:\n"
    '  - "trip_type": a label such as "short nearby escape", '
    '"multi-day mountain expedition", or "weekend river trip"\n'
    '  - "scope": short description of the trip\'s overall shape\n'
    '  - "time_unit": "hours" or "days"\n'
    '  - "normalized_interests": cleaned list of interest tags'
)


def _infer_time_unit(time_span: str) -> str:
    text = str(time_span or "").lower()
    if "hour" in text:
        return "hours"
    return "days"


def _normalize_interests(interests) -> list:
    if isinstance(interests, (list, tuple)):
        raw_items = interests
    else:
        raw_items = re.split(r"[,/]| and ", str(interests or ""), flags=re.IGNORECASE)

    normalized = []
    mapping = {
        "mountain": "mountains",
        "mountains": "mountains",
        "river": "rivers",
        "rivers": "rivers",
        "lake": "lakes",
        "lakes": "lakes",
        "forest": "forest",
        "beach": "beach",
        "historical": "historical",
        "history": "historical",
        "adventure": "adventure",
    }
    for item in raw_items:
        key = str(item).strip().lower()
        if not key:
            continue
        normalized.append(mapping.get(key, key))

    seen = set()
    deduped = []
    for item in normalized:
        if item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped or ["nature"]


def _fallback_classification(user_input: dict) -> dict:
    """Build a local classification when the LLM call is unavailable."""
    time_span = str(user_input.get("time_span", "")).strip()
    time_unit = _infer_time_unit(time_span)
    interests = _normalize_interests(user_input.get("interests"))
    primary = interests[0]

    if time_unit == "hours":
        trip_type = f"short {primary} escape"
        scope = "A compact same-day or short outing with light travel."
    else:
        trip_type = f"multi-day {primary} getaway"
        scope = "A relaxed multi-day domestic trip with sightseeing and local experiences."

    return {
        "trip_type": trip_type,
        "scope": scope,
        "time_unit": time_unit,
        "normalized_interests": interests,
    }


def _strip_markdown(text: str) -> str:
    """Remove ```json ... ``` fences or stray backticks from an LLM response."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        # Drop the opening fence (with optional language hint) and closing fence.
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def classify_trip(user_input: dict) -> dict:
    """Classify a trip from the user input dict.

    ``user_input`` always contains: ``interests``, ``budget``, ``radius_km``,
    ``time_span``. Returns a dict with keys: ``trip_type``, ``scope``,
    ``time_unit``, ``normalized_interests``.
    """
    user_message = (
        "Classify this domestic trip based on the following parameters:\n"
        f"- interests: {user_input.get('interests')}\n"
        f"- budget: {user_input.get('budget')}\n"
        f"- radius_km: {user_input.get('radius_km')}\n"
        f"- time_span: {user_input.get('time_span')}"
    )

    try:
        raw = chat_complete(_SYSTEM_PROMPT, user_message, temperature=0.0)
        cleaned = _strip_markdown(raw)
        classification = json.loads(cleaned)
    except Exception as exc:  # noqa: BLE001 - surface a clear error
        classification = _fallback_classification(user_input)
        print(
            "[classify_trip] LLM classification unavailable, using fallback: "
            f"{exc}"
        )

    print(f"[classify_trip] Classification: {json.dumps(classification, ensure_ascii=False)}")
    return classification
