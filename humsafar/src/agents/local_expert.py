"""Local Expert Agent - surfaces accurate destination-specific facts.

Tools: the RAG tool (to retrieve the selected destination's record).
"""

from crewai import Agent

from src.tools import destination_knowledge_tool

from src.agents.llm_factory import make_agent_llm

ROLE = "Local Destination Expert"
GOAL = (
    "Surface accurate, destination-specific facts - key landmarks, hidden gems, "
    "best season, and local context - for the chosen destination."
)
BACKSTORY = (
    "You are a seasoned Pakistani travel guide who has spent years walking these "
    "valleys, from the Kaghan meadows to the Hunza terraces. You are obsessive "
    "about hidden gems and seasonal timing, and you never invent places that do "
    "not exist - every landmark you mention is real and grounded in the "
    "destination knowledge base."
)

# Task description uses {destination} as a placeholder filled in Step 7.
TASK_DESCRIPTION = (
    "Use the destination_knowledge tool to retrieve the full record for the "
    "selected destination: {destination}. When calling the tool, always pass "
    "query='', radius_km=500, budget='Mid', and destination_name='{destination}'. "
    "From that record, compile an accurate facts block covering its key "
    "locations/landmarks, lesser-known hidden gems, the best season/time to "
    "visit, and useful local context (terrain, culture, access notes). Only use "
    "facts present in the retrieved record - do not invent landmarks, hotels, "
    "or places."
)
EXPECTED_OUTPUT = (
    "A structured facts block for the destination containing: "
    "(1) Key Locations - named landmarks; "
    "(2) Hidden Gems - lesser-known spots off the standard circuit; "
    "(3) Best Season - recommended time to visit; "
    "(4) Local Context - terrain, culture, and access notes."
)


def build_local_expert_agent(verbose: bool = True) -> Agent:
    """Construct the Local Expert agent with the RAG tool attached."""
    return Agent(
        role=ROLE,
        goal=GOAL,
        backstory=BACKSTORY,
        tools=[destination_knowledge_tool],
        llm=make_agent_llm(),
        allow_delegation=False,
        verbose=verbose,
    )
