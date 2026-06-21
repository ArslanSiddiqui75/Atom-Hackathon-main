"""Shared LLM utilities used by all agents.

- ``chat_complete``  — single-turn completion via the active provider
- ``build_fallback_itinerary`` — offline itinerary template that adapts to
  the actual trip length (hours vs. days, variable day count)
"""

import re

from src.config import settings


# ---------------------------------------------------------------------------
# Shared chat completion
# ---------------------------------------------------------------------------

def chat_complete(system: str, user: str, temperature: float = 0.0, timeout: float = 60.0) -> str:
    """Single chat completion via the configured LLM provider.

    Returns the raw assistant text, or raises on unrecoverable errors.
    ``timeout`` is only honoured by the OpenAI-compatible (Groq/OpenAI) path.
    """
    if settings.LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=settings.CHAT_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=temperature,
        )
        resp = llm.invoke([("system", system), ("human", user)])
        return resp.content or ""

    # OpenAI and Groq both use the OpenAI-compatible client (Groq sets base_url).
    from openai import OpenAI

    client = OpenAI(
        api_key=settings.CHAT_API_KEY,
        base_url=settings.CHAT_BASE_URL,
        timeout=timeout,
    )
    response = client.chat.completions.create(
        model=settings.CHAT_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content or ""


# ---------------------------------------------------------------------------
# Shared fallback itinerary builder (no LLM required)
# ---------------------------------------------------------------------------

def _parse_time_span(time_span: str) -> tuple[float, str]:
    """Return (value, unit) from a time_span string like '3 days' or '6 hours'."""
    text = str(time_span or "").lower().strip()
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    value = float(match.group(1)) if match else 3.0
    unit = "hours" if "hour" in text else "days"
    return value, unit


def build_fallback_itinerary(record: dict, classification: dict, user_input: dict) -> str:
    """Generate a realistic offline itinerary that adapts to the actual trip length.

    Works for same-day hour trips, single-day trips, and multi-day trips.
    Never produces a fixed Day-1/Day-2/Day-3 template regardless of the input.
    """
    destination = record.get("name", "your destination")
    time_span = user_input.get("time_span", "3 days")
    best_time = record.get("best_time_to_visit", "the current season")
    key_locations = record.get("key_locations", [])
    activities = record.get("activities", [])
    hidden_gems = record.get("hidden_gems", [])
    transport = ", ".join(record.get("local_transportation_options", []))
    airport = record.get("nearest_airport", "the nearest airport")
    trip_type = classification.get("trip_type", "relaxed getaway")

    top_activities = ", ".join(activities[:3]) if activities else "local sightseeing"
    hidden_note = hidden_gems[0] if hidden_gems else "a quieter local spot"

    value, unit = _parse_time_span(time_span)

    intro = (
        f"This {trip_type} to **{destination}** works well over {time_span}. "
        f"The best visiting window is {best_time}.\n\n"
    )
    transport_note = (
        f"\n\n**Getting around:** {transport or 'local road transport'}. "
        f"Nearest airport: {airport}."
    )

    # ---- Hour-based (same-day) trip ----------------------------------------
    if unit == "hours":
        total_hours = int(value)
        drive_hours = max(1, total_hours // 4)   # rough travel fraction
        explore_hours = total_hours - drive_hours

        sections = [
            intro,
            f"- **08:00 AM**: Depart from Islamabad and drive to {destination} (Hours 1–{drive_hours}).",
        ]
        if key_locations:
            sections.append(
                f"- **12:00 PM**: Explore {key_locations[0]}"
                + (f" and {key_locations[1]}" if len(key_locations) > 1 else "")
                + "."
            )
        if explore_hours > 3 and len(key_locations) > 2:
            sections.append(f"- **03:00 PM**: Visit {key_locations[2]} and enjoy {top_activities}.")
        sections.append(
            f"- **06:00 PM**: Begin the return drive to Islamabad. "
            f"Consider stopping for a meal en route."
        )
        sections.append(transport_note)
        return "\n\n".join(sections)

    # ---- Day-based trip ----------------------------------------------------
    num_days = max(1, int(value))

    # Distribute key locations across days (up to 2 highlights per day).
    all_highlights = list(key_locations) or [destination]
    days = []
    highlight_idx = 0

    for day_num in range(1, num_days + 1):
        day_highlights = []
        for _ in range(2):
            if highlight_idx < len(all_highlights):
                day_highlights.append(all_highlights[highlight_idx])
                highlight_idx += 1

        day_title = f"### Day {day_num}"
        day_lines = [day_title]

        if day_num == 1:
            # Travel day
            first_spot = day_highlights[0] if day_highlights else destination
            day_lines.extend([
                f"- **08:00 AM**: Depart from Islamabad and drive to {destination}.",
                f"- **03:00 PM**: Check-in at your accommodation and freshen up.",
                f"- **04:30 PM**: Spend the late afternoon at {first_spot} to settle in.",
                f"- **07:30 PM**: Dinner and rest for the night."
            ])
        elif day_num == num_days and num_days > 1:
            # Return day
            last_spot = day_highlights[0] if day_highlights else hidden_note
            day_lines.extend([
                f"- **09:00 AM**: Visit {last_spot} — a great spot to wrap up your exploration.",
                f"- **12:30 PM**: Enjoy a local lunch en route.",
                f"- **02:00 PM**: Begin the return journey to Islamabad."
            ])
        else:
            # Middle exploration days
            main = ", ".join(day_highlights) if day_highlights else top_activities
            day_lines.extend([
                f"- **09:00 AM**: Focus on exploring {main}.",
                f"- **11:00 AM**: Engage in {top_activities}.",
                f"- **01:30 PM**: Stop for lunch.",
                f"- **03:00 PM**: Continue sightseeing."
            ])
            if day_num == 2 and hidden_gems:
                day_lines.append(f"- **05:00 PM**: Detour to {hidden_note} if time allows.")
            day_lines.append(f"- **07:30 PM**: Dinner and overnight stay.")

        days.append("\n".join(day_lines))

    return intro + "\n\n" + "\n\n".join(days) + transport_note
