"""Itinerary Writer Agent — synthesizes upstream outputs into an itinerary.

Tools: none (works only on the Local Expert and Logistics outputs).
"""

from crewai import Agent

from src.agents.llm_factory import make_agent_llm

ROLE = "Itinerary Writer"
GOAL = (
    "Synthesize the Local Expert and Logistics outputs into a coherent "
    "itinerary — day-by-day, or hour-by-hour for trips spanning a single day "
    "or less."
)
BACKSTORY = (
    "You are a travel writer who turns raw facts into a flowing, realistic "
    "schedule a traveler can actually follow. You weave landmarks, hidden gems, "
    "meals, and rest into a natural rhythm without overpacking the day."
)

# Placeholders {time_span} and {time_unit} are filled in Step 7.
TASK_DESCRIPTION = (
    "Using ONLY the Local Expert's facts block and the Logistics planner's "
    "block from the previous tasks, write a coherent draft itinerary for a trip "
    "of '{time_span}'. If the trip spans a single day or less (time_unit = "
    "'{time_unit}'), write it hour-by-hour; otherwise write it day-by-day. "
    "Sequence landmarks, hidden gems, activities, meals, and accommodation into "
    "a realistic flow. Do not introduce any places, hotels, or activities that "
    "were not provided by the upstream agents."
)
EXPECTED_OUTPUT = (
    "A draft itinerary document, structured day-by-day (or hour-by-hour for a "
    "single-day-or-less trip), integrating the destination facts and logistics "
    "into a realistic, followable schedule."
)


def build_itinerary_writer_agent(verbose: bool = True) -> Agent:
    """Construct the Itinerary Writer agent (no tools)."""
    return Agent(
        role=ROLE,
        goal=GOAL,
        backstory=BACKSTORY,
        tools=[],
        llm=make_agent_llm(),
        allow_delegation=False,
        verbose=verbose,
    )
