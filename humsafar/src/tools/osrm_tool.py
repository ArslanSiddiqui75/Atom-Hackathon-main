"""OpenStreetMap routing and geocoding tools.

- ``geocode`` resolves a place name to (lat, lon) via Nominatim, preferring
  coordinates already stored in the destination records to avoid API calls.
- ``route_between`` computes real driving distance/time/directions via OSRM.

Both follow a graceful-degradation rule: on any service failure they return a
clear fallback structure (or None) instead of raising, so the itinerary can
still render without precise routing data.
"""

import requests

from src.config import settings
from src.rag.loader import load_destinations

# Realistic browser User-Agent — Nominatim rejects requests without one.
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Humsafar/1.0"
)
_TIMEOUT = 10  # seconds

# Lazily-built {lowercase name: (lat, lon)} lookup from the knowledge base.
_COORD_CACHE = None


def _stored_coordinates() -> dict:
    """Build (once) a name -> (lat, lon) map from the destination records."""
    global _COORD_CACHE
    if _COORD_CACHE is None:
        _COORD_CACHE = {}
        for doc in load_destinations():
            coords = doc.get("metadata", {}).get("coordinates", {})
            lat, lon = coords.get("lat"), coords.get("lon")
            if lat is not None and lon is not None:
                _COORD_CACHE[doc["name"].strip().lower()] = (float(lat), float(lon))
    return _COORD_CACHE


def geocode(place_name: str):
    """Resolve a place name to ``(lat, lon)``.

    Prefers coordinates stored in the destination records; otherwise queries
    Nominatim. Returns ``None`` on failure (graceful degradation).
    """
    key = (place_name or "").strip().lower()

    # 1) Prefer stored coordinates to avoid a network call.
    stored = _stored_coordinates().get(key)
    if stored:
        print(f"[geocode] '{place_name}' resolved from stored records -> {stored}")
        return stored

    # 2) Fall back to Nominatim.
    try:
        url = f"{settings.NOMINATIM_BASE_URL.rstrip('/')}/search"
        # Bias results to Pakistan — these are all domestic destinations, and an
        # unbiased query can return same-named places in other countries.
        params = {
            "q": place_name,
            "format": "json",
            "limit": 1,
            "countrycodes": "pk",
        }
        resp = requests.get(
            url, params=params, headers={"User-Agent": _USER_AGENT}, timeout=_TIMEOUT
        )
        resp.raise_for_status()
        data = resp.json()
        if not data:
            print(f"[geocode] '{place_name}' not found via Nominatim.")
            return None
        lat, lon = float(data[0]["lat"]), float(data[0]["lon"])
        print(f"[geocode] '{place_name}' resolved via Nominatim -> ({lat}, {lon})")
        return (lat, lon)
    except Exception as exc:  # noqa: BLE001 - degrade gracefully on any failure
        print(f"[geocode] Nominatim lookup failed for '{place_name}': {exc}")
        return None


def _unavailable(reason: str) -> dict:
    """Standard 'routing unavailable' fallback structure."""
    return {
        "available": False,
        "reason": reason,
        "distance_km": None,
        "duration_hours": None,
        "legs": [],
        "directions": [],
    }


def route_between(points: list) -> dict:
    """Compute driving distance/time/directions between consecutive points.

    ``points`` is a list of either place-name strings or ``(lat, lon)`` tuples.
    Returns a dict with ``available`` True plus distance/duration/directions on
    success, or the ``_unavailable`` fallback structure on any failure.
    """
    if not points or len(points) < 2:
        return _unavailable("At least two points are required for routing.")

    # Resolve points to coordinates. Skip any single point that can't be
    # geocoded rather than failing the whole route — one unknown waypoint
    # shouldn't lose routing for the entire trip.
    coords = []
    resolved_labels = []
    skipped = []
    for p in points:
        if isinstance(p, (tuple, list)) and len(p) == 2:
            coords.append((float(p[0]), float(p[1])))
            resolved_labels.append(str(p))
        else:
            resolved = geocode(str(p))
            if resolved is None:
                skipped.append(str(p))
                continue
            coords.append(resolved)
            resolved_labels.append(str(p))

    if skipped:
        print(f"[route_between] Skipped un-geocodable points: {skipped}")

    if len(coords) < 2:
        return _unavailable(
            "Not enough resolvable points to compute a route."
        )

    # OSRM expects lon,lat order, semicolon-separated.
    coord_str = ";".join(f"{lon},{lat}" for lat, lon in coords)
    url = f"{settings.OSRM_BASE_URL.rstrip('/')}/route/v1/driving/{coord_str}"
    params = {"overview": "false", "steps": "true"}

    try:
        resp = requests.get(
            url, params=params, headers={"User-Agent": _USER_AGENT}, timeout=_TIMEOUT
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:  # noqa: BLE001
        print(f"[route_between] OSRM request failed: {exc}")
        return _unavailable(f"OSRM request failed: {exc}")

    if data.get("code") != "Ok" or not data.get("routes"):
        print(f"[route_between] OSRM returned no route (code={data.get('code')}).")
        return _unavailable(f"OSRM returned no route (code={data.get('code')}).")

    route = data["routes"][0]
    distance_km = round(route.get("distance", 0) / 1000.0, 1)
    duration_hours = round(route.get("duration", 0) / 3600.0, 2)

    legs = []
    directions = []
    for leg in route.get("legs", []):
        legs.append(
            {
                "distance_km": round(leg.get("distance", 0) / 1000.0, 1),
                "duration_hours": round(leg.get("duration", 0) / 3600.0, 2),
            }
        )
        for step in leg.get("steps", []):
            man = step.get("maneuver", {})
            road = step.get("name", "")
            instr = man.get("type", "")
            if man.get("modifier"):
                instr += f" {man['modifier']}"
            directions.append(f"{instr} onto {road}".strip())

    print(
        f"[route_between] Routed {len(coords)} points: "
        f"{distance_km} km, ~{duration_hours} h."
    )
    return {
        "available": True,
        "reason": "",
        "distance_km": distance_km,
        "duration_hours": duration_hours,
        "legs": legs,
        "directions": directions,
        "waypoints": resolved_labels,
        "skipped": skipped,
    }
