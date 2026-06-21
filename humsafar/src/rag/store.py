"""Build and load the ChromaDB vector store for destination retrieval.

Embeddings are produced with OpenAI via LangChain. The store is persisted to
``chroma_db/`` at the project root, one entry per destination.
"""

import json
import os

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

from src.config import settings
from src.rag.loader import load_destinations

_PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)
# Store dir keyed by embedding provider (dimensions differ between embedders).
PERSIST_DIR = os.path.join(_PROJECT_ROOT, f"chroma_db_{settings.EMBED_PROVIDER}")
COLLECTION_NAME = "humsafar_destinations"


def _get_embeddings():
    """Embeddings for the active provider (local = free, no API key)."""
    if settings.EMBED_PROVIDER == "local":
        from langchain_community.embeddings import FastEmbedEmbeddings

        return FastEmbedEmbeddings(model_name=settings.EMBED_MODEL)

    if settings.EMBED_PROVIDER == "gemini":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        return GoogleGenerativeAIEmbeddings(
            model=settings.EMBED_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
        )

    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(
        model=settings.EMBED_MODEL,
        openai_api_key=settings.OPENAI_API_KEY,
    )


def _to_chroma_metadata(doc: dict) -> dict:
    """Flatten a loader metadata dict to Chroma-safe scalar values.

    Chroma metadata only accepts str/int/float/bool, so list and dict fields
    (``type`` tags and ``coordinates``) are JSON-encoded for storage and decoded
    again by the retriever.
    """
    meta = doc["metadata"]
    return {
        "name": doc["name"],
        "budget_range": meta.get("budget_range", ""),
        "distance_km": meta.get("distance_km") if meta.get("distance_km") is not None else -1,
        "drive_time": meta.get("drive_time", ""),
        "type": json.dumps(meta.get("type", [])),
        "coordinates": json.dumps(meta.get("coordinates", {})),
    }


def build_store() -> Chroma:
    """Embed the flattened destination documents and persist a Chroma store."""
    docs = load_destinations()

    lc_documents = [
        Document(page_content=d["text"], metadata=_to_chroma_metadata(d))
        for d in docs
    ]

    store = Chroma.from_documents(
        documents=lc_documents,
        embedding=_get_embeddings(),
        collection_name=COLLECTION_NAME,
        persist_directory=PERSIST_DIR,
    )

    print(f"Vector store built with {len(lc_documents)} destinations.")
    return store


def load_store() -> Chroma:
    """Load the existing persisted Chroma store without rebuilding."""
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=_get_embeddings(),
        persist_directory=PERSIST_DIR,
    )
    print("Vector store loaded.")
    return store
