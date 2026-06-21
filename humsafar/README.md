# Humsafar (ہمسفر) — AI Pakistan Tourism Assistant

Humsafar is a web-based, AI-powered travel planning assistant for Pakistan tourism. It matches your interests (mountains, lakes, history, beaches, etc.) to destinations using semantic retrieval (RAG) and builds a personalized, realistic travel plan featuring detailed itineraries, accommodation, dining, essentials checklists, and real OSRM-based road routing.

## 🧭 Architecture

The project has been migrated to a modern, lightweight web app stack:
- **Backend**: FastAPI server (`server.py`) serving static assets and API endpoints for RAG matching and Server-Sent Event (SSE) progress streaming.
- **Frontend**: Custom premium responsive dashboard (`humsafar/static/`) built using vanilla CSS with a light beige travel editorial theme.
- **AI Planning**: Powered by CrewAI and LangChain running destination classification, semantic matching, and itinerary generation.

## ⚙️ Configuration & Environment

The app requires one primary environment variable. Create a `humsafar/.env` file with:

```env
OPENAI_API_KEY=your-openai-api-key-here
```

### Optional Settings (Defaults Shown)
* `NOMINATIM_BASE_URL` = `https://nominatim.openstreetmap.org` (Geocoding)
* `OSRM_BASE_URL` = `https://router.project-osrm.org` (Live Road Routing)
* `REFERENCE_CITY` = `Islamabad` (Starting point)

---

## 🚀 Run Locally

### 1. Install Dependencies
Make sure you are in your virtual environment and run:
```bash
pip install -r requirements.txt
```

### 2. Start the FastAPI Server
Run the uvicorn server directly:
```bash
python humsafar/server.py
```
Or use the uvicorn command:
```bash
python -m uvicorn server:app --host 127.0.0.1 --port 8000 --app-dir humsafar
```

### 3. Open the App
Navigate to **`http://127.0.0.1:8000/`** in your browser.

---

Built with CrewAI · LangChain · ChromaDB · OpenAI · OpenStreetMap · FastAPI.
