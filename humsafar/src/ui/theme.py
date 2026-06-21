"""Shared visual theme — Organic Biophilic (sage/mint) per UI/UX Pro Max.

Design system: rounded organic cards, natural soft shadows, calm sage palette,
SVG icons (no emoji), AA contrast, focus-visible rings, reduced-motion support.
Forces light mode so it never inherits the visitor's dark preference.
"""

import gradio as gr

THEME = gr.themes.Soft(
    primary_hue=gr.themes.colors.emerald,
    secondary_hue=gr.themes.colors.teal,
    neutral_hue=gr.themes.colors.slate,
    font=[gr.themes.GoogleFont("Plus Jakarta Sans"), "system-ui", "sans-serif"],
)

JS_FORCE_LIGHT = """
function(){
  const url = new URL(window.location);
  if (url.searchParams.get('__theme') !== 'light') {
    url.searchParams.set('__theme', 'light');
    window.location.replace(url.href);
  }
}
"""

# ---- inline SVG icons (Lucide-style, stroke = currentColor) ----
_ICON_BODY = {
    "map-pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/>',
    "wallet": '<rect x="2.5" y="5" width="19" height="14" rx="3"/><path d="M16 12h.01"/><path d="M2.5 9h19"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><polygon points="15.5 8.5 13 13 8.5 15.5 11 11"/>',
    "navigation": '<polygon points="3 11 22 2 13 21 11 13 3 11"/>',
    "bed": '<path d="M3 5v14"/><path d="M3 9h15a3 3 0 0 1 3 3v7"/><path d="M3 16h18"/><path d="M7 9V6"/>',
    "utensils": '<path d="M4 3v6a2 2 0 0 0 2 2 2 2 0 0 0 2-2V3"/><path d="M6 11v10"/><path d="M18 3a3 3 0 0 0-3 3v6h3"/><path d="M18 3v18"/>',
    "map": '<polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/><path d="M9 3v15"/><path d="M15 6v15"/>',
    "mountain": '<path d="m8 4 4 8 3-3 5 11H4z"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "bag": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>',
}


def icon(name: str, size: int = 16, stroke: float = 2.0, cls: str = "") -> str:
    """Return an inline Lucide-style SVG using currentColor."""
    body = _ICON_BODY.get(name, "")
    fill = "currentColor" if name == "mountain" else "none"
    return (
        f'<svg class="ico {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="{fill}" stroke="currentColor" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root{
  --primary:#1c7a5b;
  --primary-hover:#15634a;
  --mint:#9fd0c2;
  --mint-soft:#e4f1eb;
  --cream:#f6efd8;
  --ink:#0f172a;
  --muted:#5d6b66;
  --line:#e2efe7;
  --bg:#f4f7f4;
  --card:#ffffff;
  --radius:22px;
}

/* ---- override Gradio's own theme variables so it can NEVER render dark ---- */
.gradio-container, .gradio-container .dark, .dark, gradio-app{
  --body-background-fill:var(--bg) !important;
  --background-fill-primary:#ffffff !important;
  --background-fill-secondary:#ffffff !important;
  --block-background-fill:#ffffff !important;
  --block-border-color:var(--line) !important;
  --block-label-background-fill:transparent !important;
  --block-label-text-color:var(--ink) !important;
  --block-title-background-fill:transparent !important;
  --block-title-text-color:var(--ink) !important;
  --block-info-text-color:var(--muted) !important;
  --body-text-color:var(--ink) !important;
  --body-text-color-subdued:var(--muted) !important;
  --input-background-fill:#ffffff !important;
  --input-border-color:var(--line) !important;
  --border-color-primary:var(--line) !important;
  --neutral-950:var(--ink) !important;
  --panel-background-fill:#ffffff !important;
  --color-accent-soft:var(--mint-soft) !important;
}

/* ---- shell (forced light) ---- */
.gradio-container, body, gradio-app{
  background:var(--bg) !important;
  font-family:'Plus Jakarta Sans',system-ui,sans-serif !important;
  color:var(--ink) !important;
}
.gradio-container{max-width:1160px !important;margin:0 auto !important;}
footer{display:none !important;}
.ico{display:inline-block;vertical-align:-3px;flex:none;}

/* strip default block chrome — we paint our own surfaces */
.gradio-container .block,
.gradio-container .form,
.gradio-container .gr-group,
.gradio-container .gap,
.gradio-container .panel{background:transparent !important;border:none !important;box-shadow:none !important;}

/* labels + help text */
.gradio-container label, .gradio-container label > span, .gradio-container .block-title{
  background:transparent !important;color:var(--ink) !important;
  font-weight:600 !important;font-size:.95rem !important;
}
.gradio-container .block-info, .gradio-container div[data-testid="block-info"]{
  color:var(--muted) !important;font-weight:400 !important;
}

/* inputs */
.gradio-container input[type=number],
.gradio-container input[type=text],
.gradio-container textarea,
.gradio-container input:not([type]){
  background:#fff !important;color:var(--ink) !important;
  border:1px solid var(--line) !important;border-radius:14px !important;
}
input[type=range]{accent-color:var(--primary) !important;}

/* focus-visible rings (a11y) */
.gradio-container button:focus-visible,
.gradio-container input:focus-visible,
.interest-chips label:focus-within,
.select-pills label:focus-within{
  outline:3px solid rgba(28,122,91,.4) !important;outline-offset:2px;
}

/* ---- brand bar ---- */
#brand-bar{display:flex;align-items:center;justify-content:space-between;padding:18px 4px 2px;}
#brand-bar .brand{font-weight:800;font-size:1.3rem;letter-spacing:-.01em;display:flex;align-items:center;gap:10px;color:var(--ink);}
#brand-bar .brand .mark{
  width:34px;height:34px;border-radius:11px;background:var(--primary);color:#fff;
  display:inline-flex;align-items:center;justify-content:center;box-shadow:0 6px 16px rgba(28,122,91,.35);
}
#brand-bar .urdu{font-weight:500;color:var(--muted);font-size:.98rem;}
#brand-bar .pill-tag{background:#fff;border:1px solid var(--line);border-radius:999px;padding:9px 18px;font-weight:600;font-size:.88rem;color:var(--primary);}

/* ---- hero ---- */
#humsafar-hero{padding:22px 4px 8px;}
#humsafar-hero .kicker{display:inline-flex;align-items:center;gap:7px;color:var(--primary);font-weight:700;letter-spacing:.12em;text-transform:uppercase;font-size:.74rem;margin-bottom:14px;background:var(--mint-soft);padding:7px 14px;border-radius:999px;}
#humsafar-hero h1{font-weight:800;font-size:clamp(2.3rem,5vw,3.7rem);line-height:1.05;letter-spacing:-.03em;margin:0;color:var(--ink);}
#humsafar-hero p{color:var(--muted);font-size:1.06rem;line-height:1.6;margin-top:16px;max-width:620px;}

/* ---- form card ---- */
#input-card{
  background:var(--card) !important;border-radius:26px !important;
  padding:24px 26px 28px !important;
  box-shadow:0 18px 50px rgba(20,50,40,.08) !important;
  border:1px solid var(--line) !important;margin-top:20px;
}

/* form spacing (user-tuned) */
#input-card .styler{
  padding:22px !important;
  --block-radius:8px !important;
  --block-border-width:0px !important;
  --layout-gap:1px !important;
  --form-gap-width:1px !important;
  --button-border-width:0px !important;
  --button-large-radius:0px !important;
  --button-small-radius:0px !important;
  border-radius:20px !important;
  gap:20px !important;display:flex !important;
}

/* prominent centered "mood" question (user-tuned) */
.interest-chips > span[data-testid="block-info"]{
  display:flex !important;align-items:center !important;justify-content:center !important;
  font-size:37px !important;padding:23px !important;margin-bottom:var(--spacing-xs) !important;
  font-weight:800 !important;color:var(--ink) !important;letter-spacing:-.02em;
}

/* helper text spacing (user-tuned) */
#input-card .info-text{padding-bottom:10px !important;padding-left:10px !important;}

/* ---- buttons ---- */
button.primary, .gr-button-primary{
  background:var(--primary) !important;border:none !important;color:#fff !important;
  font-weight:700 !important;border-radius:999px !important;font-size:1rem !important;
  padding:13px 26px !important;box-shadow:0 10px 24px rgba(28,122,91,.34) !important;
  transition:background .2s ease, transform .2s ease !important;
}
button.primary:hover, .gr-button-primary:hover{background:var(--primary-hover) !important;transform:translateY(-1px);}
#input-card button.primary{width:max-content !important;align-items:center !important;padding:20px !important;padding-left:20px !important;margin-left:15px !important;margin-bottom:20px !important;}
button.secondary{border-radius:999px !important;border:1px solid var(--line) !important;background:#fff !important;color:var(--ink) !important;font-weight:600 !important;}

/* ---- interest + selection chips ---- */
.interest-chips input[type=checkbox], .select-pills input[type=radio]{position:absolute;opacity:0;width:0;height:0;pointer-events:none;}
.interest-chips label, .select-pills label{
  display:inline-flex !important;align-items:center;gap:8px;
  border:1.5px solid var(--line) !important;background:#fff !important;border-radius:999px !important;
  padding:10px 18px !important;margin:5px 9px 5px 0 !important;cursor:pointer;
  font-weight:600 !important;color:var(--ink) !important;transition:all .18s ease;
}
.interest-chips label:hover, .select-pills label:hover{border-color:var(--primary) !important;background:var(--mint-soft) !important;}
.interest-chips label:has(input:checked), .select-pills label:has(input:checked){
  background:var(--primary) !important;border-color:var(--primary) !important;color:#fff !important;
  box-shadow:0 6px 16px rgba(28,122,91,.32);
}

/* ---- destination cards ---- */
.dest-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(238px,1fr));gap:18px;margin:8px 0 2px;}
.dest-card{background:#fff;border-radius:var(--radius);overflow:hidden;box-shadow:0 10px 28px rgba(20,50,40,.08);border:1px solid var(--line);transition:transform .2s ease, box-shadow .2s ease;}
.dest-card:hover{transform:translateY(-5px);box-shadow:0 22px 44px rgba(20,50,40,.15);}
.dest-card__media{height:104px;position:relative;background:linear-gradient(135deg,#bfe3d9 0%,#9fd0c2 52%,#ead9b0 100%);overflow:hidden;}
.dest-card__media svg.scene{position:absolute;bottom:0;left:0;width:100%;height:64px;display:block;}
.dest-card__media img.dest-photo{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;}
.dest-card__media .pin{position:absolute;top:11px;left:12px;color:#11473a;font-weight:700;font-size:.74rem;background:rgba(255,255,255,.82);padding:5px 11px;border-radius:999px;display:inline-flex;align-items:center;gap:5px;}
.dest-card__body{padding:15px 16px 18px;}
.dest-card__title{font-weight:800;font-size:1.18rem;letter-spacing:-.01em;color:var(--ink);}
.dest-card__sub{color:#6a7a74;font-size:.83rem;margin-top:4px;}
.dest-badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px;}
.badge{display:inline-flex;align-items:center;gap:6px;background:var(--mint-soft);color:#13211d;border-radius:999px;padding:6px 12px;font-size:.78rem;font-weight:700;}
.badge .ico{color:#13211d;}
.badge--budget{background:var(--cream);color:#5a4413;}
.badge--budget .ico{color:#5a4413;}

/* ---- status + results ---- */
.status-msg p{font-weight:600 !important;font-size:1.05rem;color:var(--ink) !important;display:flex;align-items:center;gap:8px;}
#results-area{background:#fff;border-radius:26px;padding:16px 30px 32px;box-shadow:0 18px 50px rgba(20,50,40,.07);border:1px solid var(--line);margin-top:12px;}
/* force all result content to high-contrast ink (LLM uses h3/h4 too) */
#results-area, #results-area *{color:var(--ink) !important;}
#results-area h1{font-weight:800;font-size:2.05rem;letter-spacing:-.02em;}
#results-area h2{font-weight:700;font-size:1.3rem;border-left:4px solid var(--primary);padding-left:13px;margin-top:30px;}
#results-area h3{font-weight:700;font-size:1.12rem;margin-top:20px;}
#results-area h4{font-weight:600;font-size:1rem;margin-top:16px;}
#results-area p, #results-area li{line-height:1.7;}
#results-area strong{font-weight:700;}

/* ---- key-locations photo gallery (in the plan) ---- */
.kl-gallery-wrap{margin:6px 0 4px;}
.kl-title{font-weight:700;font-size:1.3rem;color:var(--ink);border-left:4px solid var(--primary);padding-left:13px;margin:10px 0 14px;}
.kl-gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px;}
.kl-card{margin:0;border-radius:16px;overflow:hidden;background:#fff;border:1px solid var(--line);box-shadow:0 6px 18px rgba(20,50,40,.08);transition:transform .18s ease;}
.kl-card:hover{transform:translateY(-3px);}
.kl-card img{width:100%;height:130px;object-fit:cover;display:block;}
.kl-card figcaption{padding:9px 12px;font-weight:600;font-size:.86rem;color:var(--ink);}

/* ---- motion preference ---- */
@media (prefers-reduced-motion: reduce){
  *{transition:none !important;animation:none !important;}
  .dest-card:hover{transform:none;}
}
"""

BRAND_BAR = f"""
<div id="brand-bar">
  <div class="brand"><span class="mark">{icon('compass', 20)}</span>Humsafar <span class="urdu">(ہمسفر)</span></div>
  <div class="pill-tag">AI Pakistan Tourism</div>
</div>
"""

HERO = f"""
<div id="humsafar-hero">
  <div class="kicker">{icon('compass', 13)} Discover Pakistan</div>
  <h1>Your Next Trip,<br>Planned in Minutes</h1>
  <p>Tell us what you love — mountains, lakes, history, the coast — and Humsafar
  finds the right destinations and builds a complete, realistic itinerary for you.</p>
</div>
"""

# Decorative layered-hills SVG drawn into each card's media strip.
CARD_SCENE = (
    '<svg class="scene" viewBox="0 0 240 64" preserveAspectRatio="none" aria-hidden="true">'
    '<path d="M0 64 L0 40 L45 16 L90 44 L130 20 L175 46 L240 22 L240 64 Z" fill="rgba(255,255,255,.28)"/>'
    '<path d="M0 64 L0 50 L60 30 L115 52 L165 34 L240 54 L240 64 Z" fill="rgba(255,255,255,.45)"/>'
    "</svg>"
)
