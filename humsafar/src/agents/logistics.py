"""Logistics Agent - matches hotels/dining to budget and scales activities.

Tools: the RAG tool (to read the destination record).
"""

from crewai import Agent

from src.tools import destination_knowledge_tool

from src.agents.llm_factory import make_agent_llm

ROLE = "Trip Logistics Planner"
GOAL = (
    "Match hotels and restaurants to the user's stated budget tier, scale "
    "activities to the available time span, and produce a weather-aware "
    "essentials checklist and local shopping tips."
)
BACKSTORY = (
    "You are a meticulous trip logistics planner who respects budgets to the "
    "rupee and packs precisely for the weather and terrain. You never recommend "
    "a hotel above the traveler's tier, and you scale the plan so a single day "
    "is never overpacked nor a long trip left empty."
)

# Placeholders {destination}, {budget}, {time_span} are filled in Step 7.
TASK_DESCRIPTION = (
    "Use the destination_knowledge tool to read the full record for "
    "{destination}. When calling the tool, always pass query='', radius_km=500, "
    "budget='Mid', and destination_name='{destination}'. Then, for a traveler "
    "with budget tier '{budget}' and a time span of '{time_span}':\n"
    "- Recommend accommodation whose price tier matches (or is below) the budget.\n"
    "- Recommend dining options appropriate to the budget and local cuisine.\n"
    "- Select and time-scale activities to realistically fit the time span.\n"
    "- Produce a weather- and terrain-appropriate essentials/packing checklist.\n"
    "- List local shopping tips (goods worth buying).\n"
    "Only use hotels, restaurants, activities, essentials, and shopping items "
    "present in the retrieved record."
)
EXPECTED_OUTPUT = (
    "A logistics block containing: "
    "(1) Accommodation - budget-matched hotels; "
    "(2) Dining - budget-appropriate restaurants; "
    "(3) Activities - time-scaled to the trip length; "
    "(4) Essentials Checklist - weather/terrain-appropriate packing list; "
    "(5) Shopping Tips - local goods worth buying."
)


def build_logistics_agent(verbose: bool = True) -> Agent:
    """Construct the Logistics agent with the RAG tool attached."""
    return Agent(
        role=ROLE,
        goal=GOAL,
        backstory=BACKSTORY,
        tools=[destination_knowledge_tool],
        llm=make_agent_llm(),
        allow_delegation=False,
        verbose=verbose,
    )
