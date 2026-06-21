"""Reviewer Agent — checks the draft itinerary and finalizes it.

Tools: none.
"""

from crewai import Agent

from src.agents.llm_factory import make_agent_llm

ROLE = "Itinerary Reviewer / Senior Mentor"
GOAL = (
    "Check the draft itinerary for internal consistency — timing feasibility, "
    "budget alignment, weather appropriateness — and finalize it."
)
BACKSTORY = (
    "You are a senior travel editor obsessed with realistic timing and never "
    "overpacking a day. You catch impossible drive-plus-activity combinations, "
    "budget mismatches, and season/weather conflicts, then quietly correct them "
    "so the final plan is one a real traveler could follow."
)

TASK_DESCRIPTION = (
    "Review the draft itinerary from the previous task for internal "
    "consistency. Check that: each day's timing is feasible (travel time plus "
    "activities fit realistically), accommodation and dining align with the "
    "stated budget, and the activities and packing suit the destination's "
    "season and weather. Apply any corrections needed and produce the final, "
    "polished itinerary. Do not add places or services that were not already "
    "present in the draft."
)
EXPECTED_OUTPUT = (
    "The final, reviewed itinerary with any timing, budget, or weather "
    "corrections applied — ready to present to the traveler."
)


def build_reviewer_agent(verbose: bool = True) -> Agent:
    """Construct the Reviewer agent (no tools)."""
    return Agent(
        role=ROLE,
        goal=GOAL,
        backstory=BACKSTORY,
        tools=[],
        llm=make_agent_llm(),
        allow_delegation=False,
        verbose=verbose,
    )
