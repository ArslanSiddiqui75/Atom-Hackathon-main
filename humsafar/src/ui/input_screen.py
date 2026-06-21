"""Gradio input screen + destination shortlist view.

Plain-language UI only — no agent names or internal/technical terms are shown
to the traveler.
"""

import os

import gradio as gr

from src.pipeline import run_match

INTEREST_OPTIONS = ["mountains", "rivers", "forest", "beach", "historical", "adventure"]

# Friendly labels for budget tiers shown on the cards.
_TIER_LABEL = {"Low": "Budget-friendly", "Mid": "Mid-range", "High": "Premium"}

# ---- destination photos ----
# Resolve the images folder whether bundled inside humsafar/ (Hugging Face
# Spaces deploy) or sitting at the repo root (local dev).
def _resolve_image_dir() -> str:
    here = os.path.dirname(__file__)
    candidates = [
        os.path.abspath(os.path.join(here, "..", "..", "downloaded_images")),
        os.path.abspath(os.path.join(here, "..", "..", "..", "downloaded_images")),
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return candidates[0]


_IMAGE_DIR = _resolve_image_dir()
# Map each destination name to its labelled image file.
_IMAGE_MAP = {
    "Hunza Valley": "hunza.jfif",
    "Skardu Valley": "sakardu.jpg",
    "Swat Valley (Kalam)": "swat.jpg",
    "Naran Kaghan Valley": "naran.jfif",
    "Kumrat Valley": "Kumrat.jpg",
    "Gorakh Hill Station": "Gorakh Hill.jpg",
    "Margalla Hills & Islamabad": "Margalla Hills Trail 3.jpg",
    "Chitral & Kalash Valley": "Chitral & Kalash Valley.jfif",
    "Murree & Galyat": "Murree & Galyat.jfif",
    "Hingol National Park": "Hingol National Park.jfif",
    "Lahore Walled City": "walledlahore.jfif",
    "Mohenjo-daro": "unnamed.jpg",
    "Ormara Beach": "Ormara Beach.jpg",
    "Gwadar Port & Hammerhead Beach": "Ormara Beach.jpg",
    "Fairy Meadows": "Fairy Meadows.jpg",
}
_img_cache: dict = {}


def _dest_image_path(name: str) -> str | None:
    """Return the absolute filesystem path for a destination image, or None."""
    fname = _IMAGE_MAP.get(name)
    if not fname:
        return None
    path = os.path.join(_IMAGE_DIR, fname)
    return path if os.path.isfile(path) else None


def _dest_image_b64(name: str) -> str | None:
    """Return a base64 data URI for a destination image (always works, no server dependency)."""
    key = f"b64card::{name}"
    if key in _img_cache:
        return _img_cache[key]
    import base64
    path = _dest_image_path(name)
    if not path:
        _img_cache[key] = None
        return None
    try:
        with open(path, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode("ascii")
        mime = "image/jpeg"
        uri = f"data:{mime};base64,{b64}"
    except OSError:
        uri = None
    _img_cache[key] = uri
    return uri


def _dest_image_url(name: str) -> str | None:
    """Return a base64 data URI for a destination card image.

    Using base64 inline encoding is the most reliable approach in Gradio since
    /file= paths have platform-specific security restrictions on Windows.
    """
    return _dest_image_b64(name)


def location_image_url(place: str) -> str | None:
    """Return a /file= URL for a key location image, or None."""
    key = f"loc::{place}"
    if key in _img_cache:
        return _img_cache[key]
    url = None
    for ext in (".jpg", ".jfif", ".png", ".jpeg"):
        cand = os.path.join(_IMAGE_DIR, place + ext)
        if os.path.isfile(cand):
            abs_cand = os.path.abspath(cand).replace("\\", "/")
            url = "/file=" + abs_cand
            break
    _img_cache[key] = url
    return url


# Keep the old data-URI helper available for results_screen (gallery).
def location_image_datauri(place: str) -> str | None:
    """Base64 data URI for a key location image (used in plan gallery)."""
    import base64
    key = f"b64loc::{place}"
    if key in _img_cache:
        return _img_cache[key]
    uri = None
    for ext in (".jpg", ".jfif", ".png", ".jpeg"):
        cand = os.path.join(_IMAGE_DIR, place + ext)
        if os.path.isfile(cand):
            with open(cand, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode("ascii")
            mime = "image/jpeg"
            uri = f"data:{mime};base64,{b64}"
            break
    _img_cache[key] = uri
    return uri


def _candidate_card(c: dict) -> str:
    """Render a single destination as an Organic-Biophilic tour card."""
    from src.ui.theme import CARD_SCENE, icon

    name = c.get("name", "Unknown")
    tags_list = c.get("type", [])
    tags = " · ".join(tags_list) or "—"
    region = tags_list[0] if tags_list else "Pakistan"
    distance_km = c.get("distance_km")
    drive_time = c.get("drive_time", "")
    tier = _TIER_LABEL.get(c.get("budget_range", ""), c.get("budget_range", "—"))

    dist_badge = (
        f'<span class="badge">{icon("map-pin", 14)} ~{distance_km} km</span>'
        if distance_km is not None and distance_km >= 0
        else ""
    )
    # Shorten drive time (e.g. "~7 hours drive from Islamabad" -> "~7 hours").
    drive_short = drive_time.split(" drive")[0].split(" by road")[0] if drive_time else ""
    drive_badge = (
        f'<span class="badge">{icon("clock", 14)} {drive_short}</span>'
        if drive_short
        else ""
    )

    # Use a static /file= URL — no base64 encoding, loads ~80% faster.
    img_url = _dest_image_url(name)
    if img_url:
        media_inner = f'<img class="dest-photo" src="{img_url}" alt="{name}" loading="lazy"/>'
    else:
        media_inner = CARD_SCENE

    return f"""
    <div class="dest-card">
      <div class="dest-card__media">
        {media_inner}
        <span class="pin">{icon("map-pin", 12)} {region}</span>
      </div>
      <div class="dest-card__body">
        <div class="dest-card__title">{name}</div>
        <div class="dest-card__sub">{tags}</div>
        <div class="dest-badges">
          {dist_badge}
          {drive_badge}
          <span class="badge badge--budget">{icon("wallet", 14)} {tier}</span>
        </div>
      </div>
    </div>
    """


def _validate(interests, budget, radius, time_value, time_unit):
    """Return a friendly error string if any input is missing, else ''."""
    if not interests:
        return "Please pick at least one interest."
    if budget is None or budget <= 0:
        return "Please enter your budget."
    if radius is None or radius <= 0:
        return "Please set how far you're willing to travel (km)."
    if time_value is None or time_value <= 0:
        return "Please enter how long your trip is."
    if not time_unit:
        return "Please choose hours or days for your trip length."
    return ""


def find_destinations(interests, budget, radius, time_value, time_unit):
    """Generator: validate, show loading, run the match, render the shortlist.

    Yields updates for: status, shortlist HTML, selection radio, proceed button,
    and the stored user_input state.
    """
    error = _validate(interests, budget, radius, time_value, time_unit)
    if error:
        yield (
            f"{error}",
            gr.update(value="", visible=False),
            gr.update(choices=[], value=None, visible=False),
            gr.update(visible=False),
            None,
            gr.update(visible=False),
        )
        return

    time_span = f"{int(time_value)} {time_unit}"
    user_input = {
        "interests": interests,
        "budget": budget,
        "radius_km": int(radius),
        "time_span": time_span,
    }

    # Visible loading indicator.
    yield (
        "Finding the best destinations for your trip…",
        gr.update(value="", visible=False),
        gr.update(choices=[], value=None, visible=False),
        gr.update(visible=False),
        user_input,
        gr.update(visible=False),
    )

    try:
        candidates = run_match(user_input)
    except Exception:  # noqa: BLE001 - friendly message, never a stack trace
        yield (
            "Sorry, something went wrong while searching. Please try again.",
            gr.update(value="", visible=False),
            gr.update(choices=[], value=None, visible=False),
            gr.update(visible=False),
            user_input,
            gr.update(visible=False),
        )
        return

    if not candidates:
        yield (
            "No destinations matched your filters. Try widening your distance or budget.",
            gr.update(value="", visible=False),
            gr.update(choices=[], value=None, visible=False),
            gr.update(visible=False),
            user_input,
            gr.update(visible=False),
        )
        return

    cards_html = (
        '<div class="dest-grid">'
        + "".join(_candidate_card(c) for c in candidates)
        + "</div>"
    )
    names = [c.get("name", "") for c in candidates]

    # If every match is beyond the requested range, say so plainly.
    dists = [c["distance_km"] for c in candidates if c.get("distance_km", -1) >= 0]
    out_of_range = dists and all(d > int(radius) for d in dists)
    if out_of_range:
        status = (
            f"The closest matches for your interests are farther than your "
            f"{int(radius)} km range (the nearest are ~{min(dists)} km away). "
            f"Here they are — pick one to continue."
        )
    else:
        status = f"Found {len(candidates)} destination(s) for you. Pick one to continue."

    yield (
        status,
        gr.update(value=cards_html, visible=True),
        gr.update(choices=names, value=names[0], visible=True),
        gr.update(visible=True),
        user_input,
        gr.update(visible=True),  # show back_btn
    )


def build_input_screen():
    """Build the input + shortlist UI inside the current Blocks context.

    Returns a dict of handles so the app can wire selection -> results screen.
    """
    from src.ui.theme import BRAND_BAR, HERO

    gr.HTML(BRAND_BAR)
    gr.HTML(HERO)

    user_input_state = gr.State(None)
    selected_destination = gr.State(None)

    with gr.Group(elem_id="input-card"):
        interests = gr.CheckboxGroup(
            choices=INTEREST_OPTIONS,
            label="What are you in the mood for?",
            info="Pick one or more.",
            elem_classes="interest-chips",
        )
        with gr.Row():
            budget = gr.Number(
                label="Your budget (PKR)",
                value=30000,
                minimum=0,
            )
            radius = gr.Slider(
                label="How far from Islamabad? (km)",
                minimum=10,
                maximum=2300,
                step=10,
                value=350,
            )
        with gr.Row():
            time_value = gr.Number(label="Trip length", value=3, minimum=1)
            time_unit = gr.Radio(
                choices=["hours", "days"], value="days", label="Unit"
            )

        find_btn = gr.Button("Find Destinations →", variant="primary", scale=1)

    status = gr.Markdown("", elem_classes="status-msg")
    shortlist_html = gr.HTML(visible=False)
    selection = gr.Dropdown(
        choices=[],
        label="Choose your destination",
        visible=False,
        interactive=True,
        filterable=False,
        elem_classes="select-pills",
    )
    with gr.Row():
        back_btn = gr.Button("← Change search", variant="secondary", visible=False)
        proceed_btn = gr.Button("Plan My Trip →", variant="primary", visible=False)

    find_btn.click(
        fn=find_destinations,
        inputs=[interests, budget, radius, time_value, time_unit],
        outputs=[status, shortlist_html, selection, proceed_btn, user_input_state, back_btn],
    )

    # Keep the chosen destination in state as the user picks.
    selection.change(
        fn=lambda choice: choice,
        inputs=[selection],
        outputs=[selected_destination],
    )

    return {
        "user_input_state": user_input_state,
        "selected_destination": selected_destination,
        "selection": selection,
        "shortlist_html": shortlist_html,
        "back_btn": back_btn,
        "proceed_btn": proceed_btn,
        "status": status,
    }


if __name__ == "__main__":
    # Standalone launch for the Step 9 verify.
    with gr.Blocks(
        title="Humsafar (ہمسفر) — AI Pakistan Tourism Assistant"
    ) as demo:
        handles = build_input_screen()

        # Minimal standalone confirmation that a destination was selected.
        confirm = gr.Markdown("")
        handles["proceed_btn"].click(
            fn=lambda dest: (
                f"➡️ You selected **{dest}**. (Trip planning is wired up next.)"
                if dest
                else "Please select a destination first."
            ),
            inputs=[handles["selected_destination"]],
            outputs=[confirm],
        )

    demo.launch()
