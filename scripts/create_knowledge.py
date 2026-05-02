"""Build GenAI embedding indexes for all GEAP knowledge domains.

This replaces the older managed corpus helper path with the current
production-oriented retrieval pattern:

  knowledge files -> google-genai embeddings -> local JSONL index
                  -> Vertex AI Vector Search managed indexes

The local index keeps demos and evals fast. The cloud path uploads datapoints to
GCS, creates Vertex AI Vector Search indexes, and can deploy them to endpoints.

Usage:
    .venv/bin/python -m scripts.create_knowledge
    .venv/bin/python -m scripts.create_knowledge --create-indexes
    .venv/bin/python -m scripts.create_knowledge --create-indexes --deploy
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.cloud import aiplatform
from google.cloud import storage
from google.cloud.aiplatform.matching_engine import matching_engine_index_config as me_config
from google.api_core import exceptions as google_exceptions

from retrieval.documents import load_domain_documents
from retrieval.embeddings import embed_texts, embedding_model

DOMAINS = ("retail", "proptech", "manufacturing")
ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build" / "vector_index"


def _resource_display_name(domain: str, resource: str) -> str:
    return f"geap-{domain}-{resource}"


def _deployed_index_id(domain: str) -> str:
    # Vertex deployed index IDs must start with a letter and contain letters,
    # numbers, or underscores.
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", f"geap_{domain}_v1")
    return cleaned if cleaned[0].isalpha() else f"geap_{cleaned}"


def ensure_bucket(project: str, location: str) -> str:
    bucket_name = f"{project}-vector-search-staging"
    client = storage.Client(project=project)
    bucket = client.bucket(bucket_name)
    if not bucket.exists():
        bucket.create(location=location)
    ensure_vertex_ai_bucket_access(project, bucket)
    return bucket_name


def project_number(project: str) -> str:
    return os.environ.get("GOOGLE_CLOUD_PROJECT_NUMBER", "").strip()


def ensure_vertex_ai_bucket_access(project: str, bucket: storage.Bucket) -> None:
    number = project_number(project)
    if not number:
        print(
            "  skipping bucket IAM grant: GOOGLE_CLOUD_PROJECT_NUMBER is not set",
            flush=True,
        )
        return
    member = f"serviceAccount:service-{number}@gcp-sa-aiplatform.iam.gserviceaccount.com"
    try:
        policy = bucket.get_iam_policy(requested_policy_version=3)
    except google_exceptions.Forbidden:
        print("  skipping bucket IAM grant: current account cannot edit bucket IAM", flush=True)
        return
    for binding in policy.bindings:
        if binding["role"] == "roles/storage.objectViewer" and member in binding["members"]:
            return
    policy.bindings.append({"role": "roles/storage.objectViewer", "members": {member}})
    bucket.set_iam_policy(policy)
    print(f"  granted Vertex AI service agent read access to gs://{bucket.name}", flush=True)


def _upload_file(project: str, bucket_name: str, local_path: Path, blob_name: str) -> str:
    client = storage.Client(project=project)
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    blob.upload_from_filename(str(local_path))
    return f"gs://{bucket_name}/{blob_name}"


def _clear_gcs_prefix(project: str, bucket_name: str, prefix: str) -> None:
    client = storage.Client(project=project)
    bucket = client.bucket(bucket_name)
    for blob in client.list_blobs(bucket, prefix=prefix):
        blob.delete()


def _find_index(display_name: str) -> aiplatform.MatchingEngineIndex | None:
    for index in aiplatform.MatchingEngineIndex.list(filter=f'display_name="{display_name}"'):
        if index.display_name == display_name:
            return index
    return None


def _find_endpoint(display_name: str) -> aiplatform.MatchingEngineIndexEndpoint | None:
    for endpoint in aiplatform.MatchingEngineIndexEndpoint.list(filter=f'display_name="{display_name}"'):
        if endpoint.display_name == display_name:
            return endpoint
    return None


def create_or_get_index(
    *,
    domain: str,
    project: str,
    location: str,
    contents_delta_uri: str,
    dimensions: int,
    approximate_neighbors_count: int,
) -> aiplatform.MatchingEngineIndex:
    display_name = _resource_display_name(domain, "vector-index")
    existing = _find_index(display_name)
    if existing:
        print(f"  using existing Vector Search index: {existing.resource_name}", flush=True)
        return existing

    print(f"  creating Vector Search index: {display_name}", flush=True)
    return aiplatform.MatchingEngineIndex.create_tree_ah_index(
        display_name=display_name,
        contents_delta_uri=contents_delta_uri,
        dimensions=dimensions,
        approximate_neighbors_count=approximate_neighbors_count,
        leaf_node_embedding_count=500,
        leaf_nodes_to_search_percent=10,
        distance_measure_type=me_config.DistanceMeasureType.COSINE_DISTANCE,
        description=f"GEAP {domain} knowledge index built with google-genai embeddings.",
        labels={"app": "geap", "domain": domain},
        project=project,
        location=location,
        index_update_method="BATCH_UPDATE",
        sync=True,
    )


def create_or_get_endpoint(
    *,
    domain: str,
    project: str,
    location: str,
    public_endpoint_enabled: bool,
) -> aiplatform.MatchingEngineIndexEndpoint:
    display_name = _resource_display_name(domain, "vector-endpoint")
    existing = _find_endpoint(display_name)
    if existing:
        print(f"  using existing Vector Search endpoint: {existing.resource_name}", flush=True)
        return existing

    print(f"  creating Vector Search endpoint: {display_name}", flush=True)
    return aiplatform.MatchingEngineIndexEndpoint.create(
        display_name=display_name,
        public_endpoint_enabled=public_endpoint_enabled,
        description=f"GEAP {domain} public Vector Search endpoint.",
        labels={"app": "geap", "domain": domain},
        project=project,
        location=location,
        sync=True,
    )


def deploy_index(
    *,
    domain: str,
    index: aiplatform.MatchingEngineIndex,
    endpoint: aiplatform.MatchingEngineIndexEndpoint,
    min_replica_count: int,
    max_replica_count: int,
) -> str:
    deployed_index_id = _deployed_index_id(domain)
    if any(deployed.id == deployed_index_id for deployed in endpoint.deployed_indexes):
        print(f"  index already deployed as: {deployed_index_id}", flush=True)
        return deployed_index_id

    print(f"  deploying index to endpoint as: {deployed_index_id}", flush=True)
    endpoint.deploy_index(
        index=index,
        deployed_index_id=deployed_index_id,
        display_name=f"GEAP {domain} deployed index",
        min_replica_count=min_replica_count,
        max_replica_count=max_replica_count,
        sync=True,
    )
    return deployed_index_id


def write_domain_index(
    domain: str,
    upload: bool,
    project: str,
    location: str,
    create_indexes: bool,
    deploy: bool,
    public_endpoint_enabled: bool,
    approximate_neighbors_count: int,
    min_replica_count: int,
    max_replica_count: int,
) -> dict[str, Any]:
    docs = load_domain_documents(domain)
    if not docs:
        raise RuntimeError(f"no knowledge documents found for {domain}")

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    texts = [doc["text"] for doc in docs]
    print(f"[{domain}] embedding {len(texts)} document chunk(s) with {embedding_model()}", flush=True)
    embeddings = embed_texts(texts)

    local_path = BUILD_DIR / f"{domain}.jsonl"
    vector_search_path = BUILD_DIR / f"{domain}-vector-search.json"
    metadata_path = BUILD_DIR / f"{domain}-metadata.jsonl"

    with local_path.open("w") as local_f, vector_search_path.open("w") as vs_f, metadata_path.open("w") as meta_f:
        for doc, embedding in zip(docs, embeddings, strict=True):
            record = {**doc, "embedding": embedding}
            local_f.write(json.dumps(record) + "\n")

            # Vertex AI Vector Search classic JSON format.
            vs_f.write(
                json.dumps(
                    {
                        "id": doc["id"],
                        "embedding": embedding,
                    }
                )
                + "\n"
            )
            meta_f.write(json.dumps({k: v for k, v in doc.items() if k != "embedding"}) + "\n")

    result = {
        "local": str(local_path.relative_to(ROOT)),
        "vector_search": str(vector_search_path.relative_to(ROOT)),
        "metadata": str(metadata_path.relative_to(ROOT)),
    }

    if upload:
        bucket_name = ensure_bucket(project, location)
        _clear_gcs_prefix(project, bucket_name, f"vector-index/{domain}/datapoints/")
        result["gcs_batch_root"] = f"gs://{bucket_name}/vector-index/{domain}/datapoints/"
        result["gcs_datapoints"] = _upload_file(
            project,
            bucket_name,
            vector_search_path,
            f"vector-index/{domain}/datapoints/{vector_search_path.name}",
        )
        result["gcs_metadata"] = _upload_file(
            project,
            bucket_name,
            metadata_path,
            f"vector-index/{domain}/metadata/{metadata_path.name}",
        )

    if create_indexes:
        if not upload:
            raise RuntimeError("--create-indexes requires --upload")
        aiplatform.init(project=project, location=location)
        index = create_or_get_index(
            domain=domain,
            project=project,
            location=location,
            contents_delta_uri=result["gcs_batch_root"],
            dimensions=len(embeddings[0]),
            approximate_neighbors_count=approximate_neighbors_count,
        )
        result["index_resource_name"] = index.resource_name

        if deploy:
            endpoint = create_or_get_endpoint(
                domain=domain,
                project=project,
                location=location,
                public_endpoint_enabled=public_endpoint_enabled,
            )
            result["index_endpoint_resource_name"] = endpoint.resource_name
            result["deployed_index_id"] = deploy_index(
                domain=domain,
                index=index,
                endpoint=endpoint,
                min_replica_count=min_replica_count,
                max_replica_count=max_replica_count,
            )

    print(f"  local index: {result['local']}", flush=True)
    print(f"  vector search data: {result['vector_search']}", flush=True)
    if "gcs_batch_root" in result:
        print(f"  uploaded batch root: {result['gcs_batch_root']}", flush=True)
        print(f"  uploaded metadata: {result['gcs_metadata']}", flush=True)
    if "index_resource_name" in result:
        print(f"  cloud index: {result['index_resource_name']}", flush=True)
    if "index_endpoint_resource_name" in result:
        print(f"  cloud endpoint: {result['index_endpoint_resource_name']}", flush=True)
        print(f"  deployed index id: {result['deployed_index_id']}", flush=True)
    return result


def main(
    domains: list[str],
    upload: bool,
    create_indexes: bool,
    deploy: bool,
    public_endpoint_enabled: bool,
    approximate_neighbors_count: int,
    min_replica_count: int,
    max_replica_count: int,
) -> None:
    load_dotenv()
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    upload = upload or create_indexes or deploy
    create_indexes = create_indexes or deploy
    if upload and not project:
        raise SystemExit("GOOGLE_CLOUD_PROJECT is required when --upload is used")

    results = {}
    for domain in domains:
        results[domain] = write_domain_index(
            domain,
            upload,
            project,
            location,
            create_indexes,
            deploy,
            public_endpoint_enabled,
            approximate_neighbors_count,
            min_replica_count,
            max_replica_count,
        )

    print("\n--- Add / keep these in .env ---")
    print(f"LOCAL_VECTOR_INDEX_DIR={BUILD_DIR.relative_to(ROOT)}")
    if deploy:
        print("RETRIEVAL_BACKEND=vertex_vector_search")
    else:
        print("RETRIEVAL_BACKEND=local")
    if upload:
        for domain, result in results.items():
            print(f"# {domain} Vertex Vector Search batch root: {result['gcs_batch_root']}")
            print(f"{domain.upper()}_VECTOR_METADATA_GCS_URI={result['gcs_metadata']}")
            if "index_resource_name" in result:
                print(f"{domain.upper()}_VECTOR_INDEX_RESOURCE_NAME={result['index_resource_name']}")
            if "index_endpoint_resource_name" in result:
                print(f"{domain.upper()}_VECTOR_INDEX_ENDPOINT={result['index_endpoint_resource_name']}")
                print(f"{domain.upper()}_VECTOR_DEPLOYED_INDEX_ID={result['deployed_index_id']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", nargs="+", default=list(DOMAINS), choices=DOMAINS)
    ap.add_argument("--upload", action="store_true", help="Upload Vector Search JSONL to GCS")
    ap.add_argument("--create-indexes", action="store_true", help="Create managed Vertex AI Vector Search indexes")
    ap.add_argument("--deploy", action="store_true", help="Create endpoints and deploy indexes for online queries")
    ap.add_argument("--private-endpoint", action="store_true", help="Create private endpoints instead of public endpoints")
    ap.add_argument("--approximate-neighbors-count", type=int, default=10)
    ap.add_argument("--min-replica-count", type=int, default=1)
    ap.add_argument("--max-replica-count", type=int, default=1)
    args = ap.parse_args()
    main(
        args.domains,
        args.upload,
        args.create_indexes,
        args.deploy,
        not args.private_endpoint,
        args.approximate_neighbors_count,
        args.min_replica_count,
        args.max_replica_count,
    )
