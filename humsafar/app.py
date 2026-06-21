"""Humsafar (ہمسفر) — AI Pakistan Tourism Assistant.

Gradio entry point. Wires the full flow: input screen -> destination shortlist
-> final itinerary view.
"""

import os
import sys

import gradio as gr

# Force UTF-8 console output so emoji/banners (e.g. from CrewAI) don't trip the
# default Windows cp1252 encoder during the demo.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from src.pipeline import run_plan
from src.ui.input_screen import build_input_screen
from src.ui.results_screen import (
    build_key_locations_gallery,
    build_results_screen,
    format_plan,
)
from src.ui.theme import CUSTOM_CSS, JS_FORCE_LIGHT, THEME

PAGE_TITLE = "Humsafar (ہمسفر) — AI Pakistan Tourism Assistant"


def build_app() -> gr.Blocks:
    with gr.Blocks(title=PAGE_TITLE) as demo:

        # --- Screen 1: input + shortlist ---
        with gr.Column(visible=True) as input_col:
            in_handles = build_input_screen()

        # --- Screen 2: final plan ---
        with gr.Column(visible=False, elem_id="results-area") as results_col:
            out_handles = build_results_screen()

        selected_destination = in_handles["selected_destination"]
        user_input_state = in_handles["user_input_state"]
        proceed_btn = in_handles["proceed_btn"]
        back_btn = in_handles["back_btn"]
        shortlist_html = in_handles["shortlist_html"]
        selection = in_handles["selection"]
        status_in = in_handles["status"]

        def plan_and_show(destination, user_input):
            """Generator: switch to results, show step-by-step status, build and render plan.

            Outputs: input_col, results_col, status, gallery (HTML), results_md.
            """
            if not destination:
                yield (
                    gr.update(visible=True),
                    gr.update(visible=False),
                    "Please select a destination first.",
                    "",
                    "",
                )
                return

            # Step 1 — Switch to results screen immediately.
            yield (
                gr.update(visible=False),
                gr.update(visible=True),
                "**Step 1 / 3** — Classifying your trip preferences...",
                "",
                "",
            )

            try:
                # Step 2 — shown before the slow LLM call so the user isn't staring at nothing.
                yield (
                    gr.update(visible=False),
                    gr.update(visible=True),
                    f"**Step 2 / 3** — Writing your personalised itinerary for **{destination}**... *(~20-40 s)*",
                    "",
                    "",
                )
                plan = run_plan(destination, user_input or {})
            except Exception:  # noqa: BLE001 - friendly, never a stack trace
                yield (
                    gr.update(visible=False),
                    gr.update(visible=True),
                    "Something went wrong while building your plan. "
                    "Please try another destination.",
                    "",
                    "",
                )
                return

            if "error" in plan:
                yield (
                    gr.update(visible=False),
                    gr.update(visible=True),
                    f"{plan['error']}",
                    "",
                    "",
                )
                return

            # Step 3 — assembling gallery + markdown output.
            yield (
                gr.update(visible=False),
                gr.update(visible=True),
                "**Step 3 / 3** — Calculating route and assembling your plan...",
                "",
                "",
            )

            yield (
                gr.update(visible=False),
                gr.update(visible=True),
                "Here's your trip plan!",
                build_key_locations_gallery(plan, destination),
                format_plan(plan, destination),
            )

        proceed_btn.click(
            fn=plan_and_show,
            inputs=[selected_destination, user_input_state],
            outputs=[
                input_col,
                results_col,
                out_handles["status"],
                out_handles["gallery"],
                out_handles["results_md"],
            ],
        )

        def reset_to_input():
            """Return to the input screen and clear the results view."""
            return (
                gr.update(visible=True),
                gr.update(visible=False),
                "",
                "",
                "",
            )

        # "← Back" on the shortlist — clears cards without losing the input form.
        back_btn.click(
            fn=lambda: (
                gr.update(value="", visible=False),         # shortlist_html
                gr.update(choices=[], value=None, visible=False),  # selection
                gr.update(visible=False),                   # proceed_btn
                gr.update(visible=False),                   # back_btn
                "",                                         # status
            ),
            inputs=None,
            outputs=[shortlist_html, selection, proceed_btn, back_btn, status_in],
        )

        out_handles["plan_again_btn"].click(
            fn=reset_to_input,
            inputs=None,
            outputs=[
                input_col,
                results_col,
                out_handles["status"],
                out_handles["gallery"],
                out_handles["results_md"],
            ],
        )

    return demo


if __name__ == "__main__":
    # Resolve the images directory (works both locally and on HF Spaces).
    _here = os.path.dirname(os.path.abspath(__file__))
    _img_dir = os.path.join(_here, "downloaded_images")
    if not os.path.isdir(_img_dir):
        _img_dir = os.path.join(_here, "..", "downloaded_images")

    build_app().launch(
        theme=THEME,
        css=CUSTOM_CSS,
        js=JS_FORCE_LIGHT,
        allowed_paths=[_img_dir],
    )
