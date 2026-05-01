"""Retrieval + LLM answer composition.

Standard retrieve-then-read RAG. Top-k by cosine similarity over Chroma,
prepend retrieved chunks to the LLM prompt, return the model's answer.
"""

from __future__ import annotations

from core.config import get_settings
from core.events import LLMRequest
from phase_1_llm_brain.query_ollama import query_model
from phase_4_capstones.personal_quant_rag.vector_store import embed, open_store


async def retrieve(query: str, k: int = 4) -> list[str]:
    collection = open_store()
    [vec] = await embed([query])
    result = collection.query(query_embeddings=[vec], n_results=k)
    return result.get("documents", [[]])[0]


async def answer(query: str, k: int = 4) -> str:
    settings = get_settings()
    chunks = await retrieve(query, k=k)
    context = "\n\n---\n\n".join(chunks) if chunks else "(no retrieved context)"
    prompt = (
        f"You are a financial analyst. Use ONLY the context below to answer.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {query}\n\nANSWER:"
    )
    request = LLMRequest(
        model=settings.ollama_default_model,
        user_prompt=prompt,
        temperature=0.1,
        max_tokens=512,
    )
    response = await query_model(request)
    return response.text
