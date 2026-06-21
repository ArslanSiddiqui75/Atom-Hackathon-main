"""Application settings + LLM provider selection.

Chat provider is auto-selected by which key is present (precedence):
  1. "groq"   — llama-3.3-70b (FREE, fast) + local embeddings
  2. "gemini" — gemini-2.0-flash (FREE) + Google embeddings
  3. "openai" — gpt-4o-mini + OpenAI embeddings

Override with LLM_PROVIDER = groq | gemini | openai.
Embeddings are chosen to match (Groq has none, so it uses a free local embedder).
"""

import os

from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Expose keys on the environment so CrewAI / LiteLLM can find them.
if GROQ_API_KEY:
    os.environ.setdefault("GROQ_API_KEY", GROQ_API_KEY)
if GEMINI_API_KEY:
    os.environ.setdefault("GEMINI_API_KEY", GEMINI_API_KEY)

NOMINATIM_BASE_URL = os.getenv(
    "NOMINATIM_BASE_URL", "https://nominatim.openstreetmap.org"
)
OSRM_BASE_URL = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")
REFERENCE_CITY = os.getenv("REFERENCE_CITY", "Islamabad")

# Provider precedence: explicit override, else first key found.
LLM_PROVIDER = (
    os.getenv("LLM_PROVIDER")
    or ("groq" if GROQ_API_KEY else "gemini" if GEMINI_API_KEY else "openai")
).lower()

# Chat config + matching embedding provider.
CHAT_BASE_URL = None
if LLM_PROVIDER == "groq":
    CHAT_MODEL = "llama-3.3-70b-versatile"        # much better quality, still free on Groq
    AGENT_LLM = "groq/llama-3.3-70b-versatile"
    CHAT_BASE_URL = "https://api.groq.com/openai/v1"
    CHAT_API_KEY = GROQ_API_KEY
    EMBED_PROVIDER = "local"        # Groq has no embeddings
    EMBED_MODEL = "BAAI/bge-small-en-v1.5"
elif LLM_PROVIDER == "gemini":
    CHAT_MODEL = "gemini-2.0-flash"
    AGENT_LLM = "gemini/gemini-2.0-flash"
    CHAT_API_KEY = GEMINI_API_KEY
    EMBED_PROVIDER = "gemini"
    EMBED_MODEL = "models/text-embedding-004"
else:
    LLM_PROVIDER = "openai"
    CHAT_MODEL = "gpt-4o-mini"
    AGENT_LLM = "gpt-4o-mini"
    CHAT_API_KEY = OPENAI_API_KEY
    EMBED_PROVIDER = "openai"
    EMBED_MODEL = "text-embedding-3-small"

# Require the active provider's key.
_REQUIRED = {"groq": GROQ_API_KEY, "gemini": GEMINI_API_KEY, "openai": OPENAI_API_KEY}
if not _REQUIRED.get(LLM_PROVIDER):
    raise EnvironmentError(
        f"LLM_PROVIDER='{LLM_PROVIDER}' but its API key is not set. "
        "Set GROQ_API_KEY (free), GEMINI_API_KEY (free), or OPENAI_API_KEY in .env."
    )
