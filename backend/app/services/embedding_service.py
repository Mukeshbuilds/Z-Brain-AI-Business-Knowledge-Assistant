from typing import List

from google.genai import types

from app.config import get_settings
from app.services.gemini_client import execute_with_gemini_failover

settings = get_settings()


def embed_texts(texts: List[str], *, batch_size: int = 20) -> List[List[float]]:
    if not texts:
        return []
    vectors: List[List[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = execute_with_gemini_failover(
            lambda client: client.models.embed_content(
                model=settings.EMBEDDING_MODEL,
                contents=batch,
                config=types.EmbedContentConfig(
                    output_dimensionality=settings.EMBEDDING_DIMENSIONS,
                    task_type="RETRIEVAL_DOCUMENT",
                ),
            )
        )
        vectors.extend(list(e.values) for e in resp.embeddings)
    return vectors


def embed_query(query: str) -> List[float]:
    resp = execute_with_gemini_failover(
        lambda client: client.models.embed_content(
            model=settings.EMBEDDING_MODEL,
            contents=[query],
            config=types.EmbedContentConfig(
                output_dimensionality=settings.EMBEDDING_DIMENSIONS,
                task_type="RETRIEVAL_QUERY",
            ),
        )
    )
    return list(resp.embeddings[0].values)
