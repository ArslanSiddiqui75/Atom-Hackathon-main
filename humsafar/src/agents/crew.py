"""Build a trip plan with one fast LLM pass, then enrich with routing.

Uses the shared ``chat_complete`` from ``llm_factory`` (no duplicate).
Falls back to the shared ``build_fallback_itinerary`` which adapts to the
actual trip length (hours vs. days, variable day count).
"""

import json

from src.config import settings
from src.tools import route_between
from src.tools.rag_tool import _lookup_destination_record
from src.agents.llm_factory import chat_complete, build_fallback_itinerary


def _enrich_routing(record: dict) -> dict:
    """Resolve a fast point-to-point route for the selected destination."""
    name = record.get("name", "")
    waypoints = [settings.REFERENCE_CITY, name]

    print(f"[plan_trip] Routing enrichment over {len(waypoints)} waypoints...")
    routing = route_between(waypoints)
    if not routing.get("waypoints"):
        routing["waypoints"] = waypoints
    if not routing.get("available"):
        print(f"[plan_trip] Routing unavailable: {routing.get('reason')}")
    else:
        print(
            f"[plan_trip] Routing resolved: {routing.get('distance_km')} km, "
            f"~{routing.get('duration_hours')} h."
        )
    return routing


def _generate_itinerary(record: dict, classification: dict, user_input: dict) -> str:
    """Generate the itinerary in one LLM call using the destination record.

    Falls back to the shared offline builder if the LLM call fails.
    """
    system = (
        "You are a fast Pakistan trip planner. Write a practical itinerary using "
        "only the provided destination data. Keep it concise, realistic, and easy "
        "to follow. Do not invent hotels, restaurants, or landmarks not present "
        "in the provided data."
    )
    user = (
        "Create a polished itinerary for this trip.\n\n"
        f"Destination record:\n{json.dumps(record, ensure_ascii=False, indent=2)}\n\n"
        f"Trip classification:\n{json.dumps(classification, ensure_ascii=False, indent=2)}\n\n"
        f"Traveler input:\n{json.dumps(user_input, ensure_ascii=False, indent=2)}\n\n"
        "Instructions:\n"
        "- If the trip is one day or less, write it hour-by-hour.\n"
        "- Otherwise, write it day-by-day with the EXACT number of days matching the trip length.\n"
        "- Instead of vague terms like 'Morning', 'Afternoon', 'Evening', or 'Night', divide the daily activities using explicit, realistic timestamps (e.g., '09:00 AM', '01:30 PM', '05:00 PM', '08:30 PM').\n"
        "- Every scheduled activity must start with a timestamp as a bullet point, for example:\n"
        "  - **09:00 AM**: Drive from Islamabad...\n"
        "- Mention only places, activities, hotels, and restaurants from the data.\n"
        "- Keep timing believable and avoid overpacking.\n"
        "- Include short practical notes when useful.\n"
        "- Return markdown only, with the itinerary itself and no JSON."
    )

    try:
        # 60-second timeout — the 70B model occasionally needs extra time on
        # Groq's free tier; 35 s was too short and triggered unnecessary fallbacks.
        itinerary = chat_complete(system, user, temperature=0.3, timeout=60.0).strip()
        if itinerary:
            return itinerary
    except Exception as exc:  # noqa: BLE001
        print(f"[plan_trip] Fast LLM itinerary failed, using local fallback: {exc}")

    return build_fallback_itinerary(record, classification, user_input)


def plan_trip(
    selected_destination: str, classification: dict, user_input: dict
) -> dict:
    """Build and return the full trip plan dict."""
    try:
        print(f"[plan_trip] Loading record for '{selected_destination}'...")
        record = _lookup_destination_record(selected_destination)
        if record is None:
            return {
                "error": (
                    f"Sorry - we couldn't find details for "
                    f"'{selected_destination}'. Please pick another destination."
                )
            }

        print("[plan_trip] Generating itinerary with single-pass planner...")
        final_itinerary = _generate_itinerary(record, classification, user_input)
        print("[plan_trip] Itinerary generated.")

        routing = _enrich_routing(record)

        plan = {
            "itinerary": final_itinerary,
            "accommodation": record.get("hotels", []),
            "dining": record.get("restaurants", []),
            "key_locations": record.get("key_locations", []),
            "activities": record.get("activities", []),
            "essentials_checklist": record.get("essentials", []),
            "shopping_tips": record.get("shopping", []),
            "routing": routing,
        }
        print("[plan_trip] Plan assembled.")
        return plan

    except Exception as exc:  # noqa: BLE001
        print(f"[plan_trip] ERROR: {exc}")
        return {
            "error": (
                "Something went wrong while building your trip plan. "
                "Please try again in a moment."
            ),
            "detail": str(exc),
        }
