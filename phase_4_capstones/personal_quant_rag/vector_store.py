"""Vector store wrapper for the Personal Quant RAG.

ChromaDB is the default — pure Python, runs on the Pi, persists to disk.
The `embed` function uses Ollama's embedding endpoint so we don't ship a
second model runtime.
"""

from __future__ import annotations

from pathlib import Path

import httpx

from core.config import get_settings
from core.logging import get_logger

log = get_logger(__name__)

EMBED_MODEL = "nomic-embed-text"  # ~270 MB, runs fine on Pi


async def embed(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    url = f"{settings.ollama_base_url}/api/embeddings"
    async with httpx.AsyncClient(timeout=60) as client:
        out: list[list[float]] = []
        for t in texts:
            r = await client.post(url, json={"model": EMBED_MODEL, "prompt": t})
            r.raise_for_status()
            out.append(r.json()["embedding"])
        return out


def open_store(path: Path | None = None):
    """Return a Chroma collection. Imported lazily so dev env doesn't need it
    until the user opts into the `quant` extra."""
    import chromadb

    settings = get_settings()
    path = path or settings.quant_vector_store_path
    path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(path))
    return client.get_or_create_collection("quant_sector_docs")
