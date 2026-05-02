from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import urlparse

from google.cloud import aiplatform
from google.cloud import storage

from .embeddings import embed_text
from .local_index import load_index


def _domain_env(domain: str, key: str) -> str:
    domain_key = domain.upper()
    return os.environ.get(f"{domain_key}_{key}") or os.environ.get(key, "")


def _load_metadata_from_gcs(uri: str) -> list[dict[str, Any]]:
    parsed = urlparse(uri)
    if parsed.scheme != "gs" or not parsed.netloc or not parsed.path:
        return []

    client = storage.Client(project=os.environ.get("GOOGLE_CLOUD_PROJECT"))
    blob = client.bucket(parsed.netloc).blob(parsed.path.lstrip("/"))
    if not blob.exists():
        return []
    return [json_line for line in blob.download_as_text().splitlines() if (json_line := _loads_json(line))]


def _loads_json(line: str) -> dict[str, Any] | None:
    line = line.strip()
    if not line:
        return None
    try:
        return json.loads(line)
    except ValueError:
        return None


def _metadata_by_id(domain: str) -> dict[str, dict[str, Any]]:
    metadata_uri = _domain_env(domain, "VECTOR_METADATA_GCS_URI")
    records = _load_metadata_from_gcs(metadata_uri) if metadata_uri else load_index(domain)
    return {record["id"]: record for record in records if record.get("id")}


def search_vertex_vector_search(domain: str, query: str, top_k: int = 6) -> dict[str, Any]:
    endpoint_name = _domain_env(domain, "VECTOR_INDEX_ENDPOINT")
    deployed_index_id = _domain_env(domain, "VECTOR_DEPLOYED_INDEX_ID")
    if not endpoint_name or not deployed_index_id:
        return {
            "results": [],
            "error": f"Vertex Vector Search is not configured for {domain}.",
        }

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    aiplatform.init(project=project, location=location)
    endpoint = aiplatform.MatchingEngineIndexEndpoint(index_endpoint_name=endpoint_name)
    neighbors = endpoint.find_neighbors(
        deployed_index_id=deployed_index_id,
        queries=[embed_text(query)],
        num_neighbors=top_k,
        return_full_datapoint=True,
    )[0]

    metadata = _metadata_by_id(domain)
    results: list[dict[str, Any]] = []
    for neighbor in neighbors:
        record = metadata.get(neighbor.id, {})
        results.append(
            {
                "id": neighbor.id,
                "title": record.get("title"),
                "source": record.get("source"),
                "snippet": record.get("text"),
                "score": getattr(neighbor, "distance", None),
                **record.get("metadata", {}),
            }
        )
    return {"results": results, "backend": "vertex_ai_vector_search"}
