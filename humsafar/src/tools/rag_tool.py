"""CrewAI-compatible retrieval tool wrapping the destination RAG layer.

Exposes two capabilities to the Local Expert agent:
  - semantic shortlist retrieval (``retrieve_destinations``)
  - single-destination full-record lookup (from the JSON knowledge base)
"""

import json
import os
from typing import Optional

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from src.rag.loader import DESTINATIONS_DIR
from src.rag.retriever import retrieve_destinations


def _lookup_destination_record(name: str):
    """Return the full JSON record for a destination by name, or None."""
    target = (name or "").strip().lower()
    if not os.path.isdir(DESTINATIONS_DIR):
        return None
    for fname in os.listdir(DESTINATIONS_DIR):
        if not fname.endswith(".json"):
            continue
        with open(os.path.join(DESTINATIONS_DIR, fname), encoding="utf-8") as fh:
            record = json.load(fh)
        if record.get("name", "").strip().lower() == target:
            return record
    return None


class DestinationKnowledgeInput(BaseModel):
    """Arguments for the destination knowledge tool."""

    query: Optional[str] = Field(
        default=None,
        description=(
            "Free-text description of the kind of trip or place the traveler "
            "wants (e.g. 'snowy mountains with lakes for photography'). Leave "
            "empty when looking up a single destination by name."
        ),
    )
    radius_km: Optional[int] = Field(
        default=None,
        description="Maximum acceptable driving distance in km from the reference city.",
    )
    budget: Optional[str] = Field(
        default=None,
        description="Budget tier: one of 'Low', 'Mid', or 'High'.",
    )
    destination_name: Optional[str] = Field(
        default=None,
        description=(
            "Optional. If set, return the full detailed record for that single "
            "named destination (hotels, restaurants, essentials, hidden gems) "
            "instead of a shortlist."
        ),
    )


class DestinationKnowledgeTool(BaseTool):
    name: str = "destination_knowledge"
    description: str = (
        "Retrieve Pakistan travel destination knowledge. Provide a 'query' to "
        "get a ranked shortlist of matching destinations filtered by 'radius_km' "
        "and 'budget'. Alternatively, provide 'destination_name' to fetch the "
        "full detailed record (hotels, restaurants, activities, essentials, "
        "shopping, hidden gems) for one place."
    )
    args_schema: type[BaseModel] = DestinationKnowledgeInput

    def _run(
        self,
        query: Optional[str] = None,
        radius_km: Optional[int] = None,
        budget: Optional[str] = None,
        destination_name: Optional[str] = None,
    ) -> str:
        # Single-destination detailed lookup mode.
        if destination_name:
            print(f"[destination_knowledge] record lookup: '{destination_name}'")
            record = _lookup_destination_record(destination_name)
            if record is None:
                return json.dumps(
                    {"error": f"No record found for '{destination_name}'."}
                )
            return json.dumps(record, ensure_ascii=False)

        # Shortlist retrieval mode.
        print(
            f"[destination_knowledge] shortlist query='{query}' "
            f"radius_km={radius_km or 500} budget='{budget or 'Mid'}'"
        )
        candidates = retrieve_destinations(query or "", radius_km or 500, budget or "Mid")
        return json.dumps(candidates, ensure_ascii=False)


# Singleton instance exposed to the agents.
destination_knowledge_tool = DestinationKnowledgeTool()
