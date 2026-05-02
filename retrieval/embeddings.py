from __future__ import annotations

import os
import time

from google import genai


def embedding_model() -> str:
    return os.environ.get("EMBEDDING_MODEL", "text-embedding-004")


def _client() -> genai.Client:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    return genai.Client(vertexai=True, project=project, location=location)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    embeddings: list[list[float]] = []
    for text in texts:
        last_error: Exception | None = None
        for attempt in range(1, 4):
            try:
                client = _client()
                response = client.models.embed_content(
                    model=embedding_model(),
                    contents=text,
                )
                embeddings.append(list(response.embeddings[0].values))
                break
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt == 3:
                    raise
                time.sleep(attempt * 2)
        if last_error is not None and len(embeddings) < len(texts):
            continue
    return embeddings


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]
