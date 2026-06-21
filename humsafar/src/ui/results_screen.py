"""Gradio final itinerary view — renders the full plan in ordered sections."""

import gradio as gr

_TIER_LABEL = {"Low": "Budget-friendly", "Mid": "Mid-range", "High": "Premium"}


def _fmt_accommodation(hotels: list) -> str:
    if not hotels:
        return "_No accommodation details available._"
    lines = []
    for h in hotels:
        tier = _TIER_LABEL.get(h.get("price_tier", ""), h.get("price_tier", ""))
        lines.append(
            f"- **{h.get('name', 'Hotel')}** ({tier}) — {h.get('description', '')}"
        )
    return "\n".join(lines)


def _fmt_dining(restaurants: list) -> str:
    if not restaurants:
        return "_No dining details available._"
    lines = []
    for r in restaurants:
        tier = _TIER_LABEL.get(r.get("price_tier", ""), r.get("price_tier", ""))
        lines.append(
            f"- **{r.get('name', 'Restaurant')}** — {r.get('cuisine', '')} ({tier})"
        )
    return "\n".join(lines)


def _fmt_bullets(items: list) -> str:
    if not items:
        return "_None listed._"
    return "\n".join(f"- {i}" for i in items)


def _fmt_routing(routing: dict) -> str:
    """Render routing info, with a graceful note if it was unavailable."""
    if not routing or not routing.get("available"):
        return (
            "_Live routing wasn't available right now, so precise drive distances "
            "and times couldn't be calculated. The plan above is still complete._"
        )

    lines = []
    waypoints = routing.get("waypoints", [])
    if waypoints:
        lines.append("**Route:** " + " → ".join(waypoints))
    if routing.get("distance_km") is not None:
        lines.append(f"**Total driving distance:** ~{routing['distance_km']} km")
    if routing.get("duration_hours") is not None:
        lines.append(f"**Estimated driving time:** ~{routing['duration_hours']} hours")

    legs = routing.get("legs", [])
    if len(waypoints) == len(legs) + 1 and legs:
        leg_lines = []
        for i, leg in enumerate(legs):
            frm, to = waypoints[i], waypoints[i + 1]
            leg_lines.append(
                f"  - {frm} → {to}: ~{leg.get('distance_km')} km, "
                f"~{leg.get('duration_hours')} h"
            )
        if leg_lines:
            lines.append("**Legs:**\n" + "\n".join(leg_lines))

    return "\n\n".join(lines)


def format_plan(plan: dict, destination: str = "") -> str:
    """Build the full plan markdown with all eight sections in exact order."""
    if not plan or "error" in plan:
        msg = (plan or {}).get(
            "error", "Sorry, we couldn't build your plan. Please try again."
        )
        return f"### 😕 {msg}"

    title = f"# Your Trip to {destination}\n" if destination else "# Your Trip Plan\n"

    sections = [
        title,
        "## Itinerary",
        plan.get("itinerary", "_No itinerary available._"),
        "## Accommodation",
        _fmt_accommodation(plan.get("accommodation", [])),
        "## Dining",
        _fmt_dining(plan.get("dining", [])),
        "## Key Locations",
        _fmt_bullets(plan.get("key_locations", [])),
        "## Activities",
        _fmt_bullets(plan.get("activities", [])),
        "## Essentials Checklist",
        _fmt_bullets(plan.get("essentials_checklist", [])),
        "## Shopping Tips",
        _fmt_bullets(plan.get("shopping_tips", [])),
        "## Routing",
        _fmt_routing(plan.get("routing", {})),
    ]
    return "\n\n".join(sections)


def build_key_locations_gallery(plan: dict, destination: str = "") -> str:
    """Build an HTML photo strip of the destination's key locations.

    Only locations that have a matching image are shown; returns "" if none do.
    """
    from src.ui.input_screen import location_image_datauri

    if not plan or "error" in plan:
        return ""

    cards = []
    for loc in plan.get("key_locations", []):
        uri = location_image_datauri(loc)
        if not uri:
            continue
        cards.append(
            f'<figure class="kl-card">'
            f'<img src="{uri}" alt="{loc}" loading="lazy">'
            f'<figcaption>{loc}</figcaption></figure>'
        )

    if not cards:
        return ""

    title = f"Highlights of {destination}" if destination else "Highlights"
    return (
        f'<div class="kl-gallery-wrap"><h2 class="kl-title">{title}</h2>'
        f'<div class="kl-gallery">{"".join(cards)}</div></div>'
    )


def build_results_screen():
    """Build the results view inside the current Blocks context.

    Returns handles so the app can populate it and wire the reset button.
    """
    status = gr.Markdown("", elem_classes="status-msg")
    gallery = gr.HTML("")
    results_md = gr.Markdown("")
    plan_again_btn = gr.Button("← Plan another trip", variant="secondary")

    return {
        "status": status,
        "gallery": gallery,
        "results_md": results_md,
        "plan_again_btn": plan_again_btn,
    }
