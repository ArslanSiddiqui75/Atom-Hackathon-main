"""Load destination JSON records and flatten them into RAG documents.

Each destination is turned into a single natural-language paragraph so that
semantic retrieval behaves as genuine RAG (embedding the meaning of the place)
rather than plain metadata filtering.
"""

import glob
import json
import os

# data/destinations relative to the project root (two levels up from this file)
_PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)
DESTINATIONS_DIR = os.path.join(_PROJECT_ROOT, "data", "destinations")


def _flatten_record(record: dict) -> str:
    """Build a single descriptive paragraph from a destination record."""
    name = record.get("name", "This destination")
    type_tags = ", ".join(record.get("type", []))
    dist = record.get("distance_from_reference", {})
    distance_km = dist.get("distance_km")
    drive_time = dist.get("drive_time", "")
    key_locations = ", ".join(record.get("key_locations", []))
    activities = ", ".join(record.get("activities", []))
    best_time = record.get("best_time_to_visit", "")
    budget = record.get("budget_range", "")
    hidden_gems = ", ".join(record.get("hidden_gems", []))
    description = record.get("description", "")
    tags = ", ".join(record.get("tags", []))

    parts = [f"{name} is a destination in Pakistan known for its {type_tags} landscapes."]

    if description:
        parts.append(description)

    if distance_km is not None:
        sentence = f"It lies approximately {distance_km} km from the reference city"
        if drive_time:
            sentence += f" ({drive_time})"
        parts.append(sentence + ".")

    if key_locations:
        parts.append(f"Notable places to see include {key_locations}.")

    if activities:
        parts.append(f"Popular activities here are {activities}.")

    if best_time:
        parts.append(f"The best time to visit is {best_time}.")

    if budget:
        parts.append(f"It is generally a {budget} budget destination.")

    if hidden_gems:
        parts.append(f"Lesser-known hidden gems off the standard tourist circuit include {hidden_gems}.")

    if tags:
        parts.append(f"Keywords: {tags}.")

    return " ".join(parts)


def load_destinations() -> list:
    """Read every JSON file in data/destinations/ and flatten to RAG documents.

    Returns a list of dicts, each with:
        - text:     flattened descriptive paragraph (for embedding)
        - name:     destination name
        - metadata: dict with budget_range, distance_km, type (tags), coordinates
    """
    documents = []
    pattern = os.path.join(DESTINATIONS_DIR, "*.json")

    for path in sorted(glob.glob(pattern)):
        with open(path, encoding="utf-8") as fh:
            record = json.load(fh)

        dist = record.get("distance_from_reference", {})
        coords = record.get("coordinates", {})

        metadata = {
            "budget_range": record.get("budget_range", ""),
            "distance_km": dist.get("distance_km"),
            "drive_time": dist.get("drive_time", ""),
            "type": record.get("type", []),
            "coordinates": coords,
        }

        documents.append(
            {
                "text": _flatten_record(record),
                "name": record.get("name", ""),
                "metadata": metadata,
            }
        )

    print(f"Loaded {len(documents)} destinations.")
    return documents
