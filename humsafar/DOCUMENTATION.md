# Humsafar (ہمسفر) — AI Pakistan Tourism Assistant
### Full Project Documentation

---

## 1. What is Humsafar?

**Humsafar** ("travel companion" in Urdu) is an AI-powered travel planning assistant for
**domestic tourism in Pakistan**. A user describes the kind of trip they want — interests,
budget, how far they'll travel, and how long they have — and Humsafar:

1. **Classifies** the trip into a structured shape.
2. **Recommends** 1–5 matching destinations (a shortlist of cards).
3. **Plans** a complete, day-by-day (or hour-by-hour) itinerary for the chosen destination,
   including hotels, dining, activities, a packing checklist, shopping tips, and **real
   driving routes** from OpenStreetMap.

It is built as a **multi-agent system** (CrewAI) on top of a **RAG knowledge base**
(ChromaDB + OpenAI embeddings), wrapped in a clean **Gradio** web UI.

---

## 2. The problem it solves

Planning a trip in Pakistan today means juggling scattered blogs, outdated forums, and
guesswork about distances, seasons, and budgets. Generic AI chatbots hallucinate places
that don't exist and can't ground answers in real data or real routing.

Humsafar fixes this by:
- **Grounding** every recommendation in a curated destination knowledge base (no invented places).
- **Respecting real constraints** — distance from Islamabad, trip length feasibility, and budget tier.
- **Giving a finished, realistic plan** — not a chat transcript — with real OpenStreetMap distances and times.

---

## 3. Core features (mapped to requirements)

| # | Feature | How it works |
|---|---------|--------------|
| FR-1 | Trip parameter input | Interests, budget (PKR), distance radius, trip length + unit |
| FR-2 | Trip classification | `gpt-4o-mini` returns structured JSON (trip type, scope, time unit, normalized interests) — visible in logs |
| FR-3 | Destination shortlist (1–5) | Interest-aware semantic retrieval, filtered by radius + budget |
| FR-4 | Single selection | User picks one destination to plan |
| FR-5 | Day-by-day / hour-by-hour | Hour-by-hour for single-day trips, day-by-day otherwise |
| FR-6 | Budget-matched hotels + dining | Pulled from the destination record, tier-matched |
| FR-7 | Key locations | Named landmarks per destination |
| FR-8 | Time-scaled activities | Logistics agent scales activities to trip length |
| FR-9 | Weather-aware essentials | Packing checklist appropriate to terrain/season |
| FR-10 | Shopping tips | Local goods worth buying |
| FR-11 | OpenStreetMap routing | Nominatim geocoding + OSRM driving distance/time |
| FR-12 | Single readable plan view | One Gradio page, 8 ordered sections |

---

## 4. Architecture overview

```
            ┌─────────────────────────────────────────────────────┐
            │                    Gradio UI                         │
            │   input screen → destination shortlist → plan view   │
            └───────────────┬─────────────────────────────────────┘
                            │ run_match() / run_plan()
            ┌───────────────▼─────────────────────────────────────┐
            │                   pipeline.py                        │
            │  classify → interest-aware retrieval → Planning Crew │
            └───────┬───────────────┬───────────────┬─────────────┘
                    │               │               │
        ┌───────────▼──┐   ┌────────▼────────┐  ┌───▼───────────────┐
        │ classifier   │   │  RAG layer      │  │  Planning Crew     │
        │ (gpt-4o-mini)│   │  loader/store/  │  │  (CrewAI, 4 agents)│
        │              │   │  retriever      │  │                    │
        └──────────────┘   └───────┬─────────┘  └───┬────────────────┘
                                    │                │
                           ┌────────▼──────┐   ┌─────▼──────────────┐
                           │  ChromaDB     │   │  Tools             │
                           │  (OpenAI      │   │  RAG tool + OSM     │
                           │   embeddings) │   │  routing/geocoding  │
                           └───────────────┘   └────────────────────┘
```

---

## 5. The data flow, step by step

### A. Matching (shortlist) — `run_match()`
1. **Classify** the user input with `gpt-4o-mini` → `{trip_type, scope, time_unit, normalized_interests}`.
2. **Map interests → destination types** (e.g. "beach" → `Beach`, "mountains, lakes" → `Mountains, Lake`).
3. **Compute the effective travel radius** = `min(user's distance slider, what the trip length allows)`.
   - Trip length → max one-way distance is **monotonic**: more time never means less range.
4. **Retrieve** from ChromaDB via semantic similarity, then apply **tiered filtering**:
   - Tier 1: interest match + within radius + budget *(ideal)*
   - Tier 2: interest match + budget *(relax radius — e.g. far beaches)*
   - Tier 3: within radius + budget *(relax interest)*
   - Tier 4: budget only *(last resort)*
5. Return **1–5 candidates** (name, type, distance/drive time, budget tier).

### B. Planning (full itinerary) — `run_plan()` → `plan_trip()`
1. Load the selected destination's full JSON record.
2. Run the **Planning Crew sequentially**:
   - **Local Expert** → key locations, hidden gems, best season, local context (uses RAG tool).
   - **Logistics** → budget-matched hotels/dining, time-scaled activities, essentials, shopping (uses RAG tool).
   - **Itinerary Writer** → synthesizes a day-by-day / hour-by-hour draft (no tools).
   - **Reviewer** → checks timing/budget/weather feasibility, finalizes (no tools).
3. **Routing enrichment** — geocode the destination + key locations and call OSRM for real driving distance/time. Degrades gracefully if OSM is down or a place can't be geocoded.
4. Return the plan as **8 ordered sections**: `itinerary, accommodation, dining, key_locations, activities, essentials_checklist, shopping_tips, routing`.

---

## 6. Key components

### Knowledge base — `data/destinations/*.json`
15 curated Pakistani destinations (Hunza, Skardu, Naran, Swat, Kumrat, Fairy Meadows,
Chitral, Murree, Margalla/Islamabad, Lahore Walled City, Mohenjo-daro, Gorakh Hill,
Gwadar, Ormara, Hingol). Each record has a consistent schema (type, coordinates,
distance, season, budget tier, key locations, activities, hotels, restaurants, essentials,
shopping, hidden gems) plus rich extras (weather by season, permits, transport, airport).
**Adding a destination = dropping in a new JSON file — no code changes.**

### RAG layer — `src/rag/`
- **`loader.py`** — flattens each record into a natural-language paragraph (so retrieval is
  genuine semantic RAG, not metadata filtering) + metadata for filtering.
- **`store.py`** — embeds with OpenAI `text-embedding-3-small` into a persisted ChromaDB.
- **`retriever.py`** — interest-aware, tiered semantic retrieval with radius + budget filters.

### Tools — `src/tools/`
- **`osrm_tool.py`** — `geocode()` (prefers stored coordinates, falls back to Nominatim with
  a Pakistan bias) and `route_between()` (OSRM driving routes). Both **never crash** — they
  degrade gracefully so the plan always renders.
- **`rag_tool.py`** — a CrewAI tool exposing shortlist retrieval + single-record lookup to agents.

### Agents — `src/agents/`
Four CrewAI agents (one file each) + `crew.py` that assembles them into a sequential
Planning Crew, plus `classifier.py` for the trip-type step.

### Pipeline — `src/pipeline.py`
End-to-end orchestration: `run_match()` and `run_plan()`, plus the budget→tier,
interest→type, and trip-length→distance logic.

### UI — `src/ui/` + `app.py`
- **`input_screen.py`** — input form, destination cards (with photos), selector.
- **`results_screen.py`** — the 8-section plan view.
- **`theme.py`** — the design system (CSS, SVG icons, palette).
- **`app.py`** — wires input → shortlist → results.

---

## 7. Tech stack

| Layer | Technology |
|-------|-----------|
| Multi-agent orchestration | **CrewAI** |
| LLM | **OpenAI gpt-4o-mini** (classification + agents) |
| Embeddings | **OpenAI text-embedding-3-small** |
| Vector store | **ChromaDB** (persisted) |
| RAG framework | **LangChain** (community Chroma + OpenAI integrations) |
| Routing / geocoding | **OpenStreetMap** — Nominatim + OSRM, **geopy** for distance |
| Web UI | **Gradio 6** |
| Language | **Python 3.12** |

---

## 8. Design system (UI/UX)

- **Style:** Organic Biophilic — calm, nature-led, rounded organic cards, soft natural shadows.
- **Palette:** sage/mint, AA-contrast (deep sage `#1C7A5B` for CTAs with white text; soft mint surfaces).
- **Typography:** Plus Jakarta Sans (friendly geometric).
- **Icons:** inline Lucide-style **SVG** (no emoji-as-icons).
- **Accessibility:** focus-visible rings, `prefers-reduced-motion`, forced light mode (theme-proof).
- **Cards:** real destination photos with a region pin and badges (distance, drive time, budget).

---

## 9. Notable engineering decisions

- **Interest-aware retrieval** — picking "beach" returns beaches, never nearby mountains, even
  when all beaches are far. Solved with interest→type mapping + tiered fallback.
- **Trip-length feasibility** — a 3-hour trip won't suggest an 8-hour-away place. The
  trip-length→distance curve is **monotonic** and scales for multi-day trips (a week-long
  trip can reach the coast).
- **Graceful degradation** — if OpenStreetMap or a geocode fails, the plan still renders with a
  clear "routing unavailable" note instead of crashing.
- **Honest out-of-range messaging** — if the only matches for an interest are farther than the
  user's range (Pakistan's beaches are 1700+ km away), it says so instead of silently swapping intent.
- **Data-driven** — destinations are plain JSON; the knowledge base grows without code changes.

---

## 10. Project structure

```
humsafar/
  app.py                     # Gradio entry point (wires the flow)
  requirements.txt
  .env / .env.example        # OPENAI_API_KEY + OSM config
  data/destinations/*.json   # 15-destination knowledge base
  downloaded_images/         # destination + landmark photos
  src/
    config/settings.py       # env loading + validation
    rag/
      loader.py  store.py  retriever.py
    tools/
      osrm_tool.py  rag_tool.py
    agents/
      classifier.py
      local_expert.py  logistics.py  itinerary_writer.py  reviewer.py
      crew.py                # assembles + runs the Planning Crew
    pipeline.py              # run_match() / run_plan()
    ui/
      input_screen.py  results_screen.py  theme.py
```

---

## 11. Setup & run

```bash
pip install -r requirements.txt
cp .env.example .env          # add your OPENAI_API_KEY
python app.py                 # opens the Gradio app
```

Smoke test (classify → shortlist → full plan):
```bash
python src/pipeline.py
```

---

## 12. Deployment

Deployed to **Hugging Face Spaces** (Gradio SDK):
- `OPENAI_API_KEY` is stored as a **Space secret** (never committed).
- The vector store rebuilds automatically on first use (~15 records).
- `deploy_hf.py` automates create-Space + upload + secret.

---

## 13. Performance

- **Shortlist:** ~5–10 seconds (one classification call + retrieval).
- **Full plan:** ~30–60 seconds (four sequential agents + routing geocoding).

---

## 14. Limitations & future work

- Hotel/restaurant/hidden-gem details are partly illustrative LLM suggestions, not verified live listings.
- Plan latency is bound by sequential agents — could be parallelized or cached.
- Pakistan's only beaches are 1700+ km from Islamabad, so beach trips require long durations.
- Future: live hotel pricing APIs, user accounts/saved trips, weather API integration,
  multi-city routes, Urdu UI, image gallery per key location.

---

*Built with CrewAI · LangChain · ChromaDB · OpenAI · OpenStreetMap · Gradio.*
