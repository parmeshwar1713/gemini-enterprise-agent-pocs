"""Deploy any (or all) of the three orchestrators to Vertex Agent Runtime.

Usage:
    .venv/bin/python -m scripts.deploy --agents retail proptech manufacturing
    .venv/bin/python -m scripts.deploy --agents retail
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import importlib
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import vertexai
from dotenv import load_dotenv
from google.cloud import storage
from vertexai import agent_engines

AGENT_PACKAGES = {
    "retail": "retail_agent",
    "proptech": "proptech_agent",
    "manufacturing": "manufacturing_agent",
}

BASE_REQUIREMENTS = [
    "google-adk>=1.18,<2",
    "google-genai>=1.72.0",
    "google-cloud-aiplatform[agent-engines]>=1.125.0",
    "google-cloud-bigquery>=3.25.0",
    "google-cloud-discoveryengine>=0.13.0",
    "google-cloud-storage>=2.18.0",
    "httpx>=0.27.0",
    "tenacity>=9,<10",
    "pydantic-settings>=2.5.0",
]

ROOT = Path(__file__).resolve().parent.parent
BUILD_VECTOR_INDEX = ROOT / "build" / "vector_index"
DIST_DIR = ROOT / "build" / "agent_engine_dist"
WHEEL_DISTRIBUTION = "geap_agents_poc"
WHEEL_VERSION = "0.1.0"

PACKAGE_SOURCES = {
    "retail_agent": ROOT / "agents" / "retail_agent",
    "proptech_agent": ROOT / "agents" / "proptech_agent",
    "manufacturing_agent": ROOT / "agents" / "manufacturing_agent",
    "retrieval": ROOT / "retrieval",
    "geap_vector_index": BUILD_VECTOR_INDEX,
}

ENV_VARS = [
    "GOOGLE_GENAI_USE_VERTEXAI",
    "ORCHESTRATOR_MODEL",
    "WORKER_MODEL",
    "EMBEDDING_MODEL",
    "RETRIEVAL_BACKEND",
    "LOCAL_VECTOR_INDEX_DIR",
    "TOOLS_SERVER_URL",
    "BQ_DATASET",
    "BQ_ORDERS_TABLE",
    "BQ_CATALOG_TABLE",
    "VECTOR_INDEX_ENDPOINT",
    "VECTOR_DEPLOYED_INDEX_ID",
    "VECTOR_METADATA_GCS_URI",
    "RETAIL_VECTOR_INDEX_ENDPOINT",
    "RETAIL_VECTOR_DEPLOYED_INDEX_ID",
    "RETAIL_VECTOR_METADATA_GCS_URI",
    "PROPTECH_VECTOR_INDEX_ENDPOINT",
    "PROPTECH_VECTOR_DEPLOYED_INDEX_ID",
    "PROPTECH_VECTOR_METADATA_GCS_URI",
    "MANUFACTURING_VECTOR_INDEX_ENDPOINT",
    "MANUFACTURING_VECTOR_DEPLOYED_INDEX_ID",
    "MANUFACTURING_VECTOR_METADATA_GCS_URI",
]


def ensure_bucket(project: str, location: str) -> str:
    bucket_name = f"{project}-adk-staging"
    client = storage.Client(project=project)
    bucket = client.bucket(bucket_name)
    if not bucket.exists():
        bucket.create(location=location)
    return f"gs://{bucket_name}"


def deployment_env() -> dict[str, str]:
    env = {key: value for key in ENV_VARS if (value := os.environ.get(key))}
    # The local index directory is bundled with extra_packages. Keeping this
    # relative path lets local mode work in Agent Engine until online Vector
    # Search endpoint deployment is available.
    env.setdefault("RETRIEVAL_BACKEND", "local")
    if env["RETRIEVAL_BACKEND"].strip().lower() == "local":
        env["LOCAL_VECTOR_INDEX_DIR"] = "vector_index"
    return env


def validate_deploy_inputs() -> None:
    missing = [path for path in PACKAGE_SOURCES.values() if not path.exists()]
    if missing:
        formatted = "\n".join(f"  - {path}" for path in missing)
        raise SystemExit(
            "Missing deployment package(s). Run `make knowledge` first if the "
            f"vector index is missing:\n{formatted}"
        )

    tools_url = os.environ.get("TOOLS_SERVER_URL", "")
    if "localhost" in tools_url or "127.0.0.1" in tools_url:
        raise SystemExit(
            "TOOLS_SERVER_URL points to localhost. Deploy tools_server to Cloud Run "
            "first, set TOOLS_SERVER_URL to the Cloud Run URL, then retry."
        )


def _wheel_record_hash(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    return "sha256=" + base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _write_wheel_file(
    wheel: ZipFile,
    records: list[tuple[str, str, str]],
    archive_name: str,
    data: bytes,
) -> None:
    wheel.writestr(archive_name, data)
    records.append((archive_name, _wheel_record_hash(data), str(len(data))))


def _iter_source_files(source: Path) -> list[Path]:
    ignored_dirs = {"__pycache__", ".adk"}
    files: list[Path] = []
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        if any(part in ignored_dirs for part in path.parts):
            continue
        if path.suffix == ".pyc":
            continue
        files.append(path)
    return files


def build_deployment_wheel() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    wheel_name = f"{WHEEL_DISTRIBUTION}-{WHEEL_VERSION}-py3-none-any.whl"
    wheel_path = DIST_DIR / wheel_name
    if wheel_path.exists():
        wheel_path.unlink()

    dist_info = f"{WHEEL_DISTRIBUTION}-{WHEEL_VERSION}.dist-info"
    records: list[tuple[str, str, str]] = []

    with ZipFile(wheel_path, "w", ZIP_DEFLATED) as wheel:
        for package_name, source in PACKAGE_SOURCES.items():
            for file_path in _iter_source_files(source):
                archive_name = str(Path(package_name) / file_path.relative_to(source))
                _write_wheel_file(wheel, records, archive_name, file_path.read_bytes())
            if package_name == "geap_vector_index":
                init_name = f"{package_name}/__init__.py"
                if not any(record[0] == init_name for record in records):
                    _write_wheel_file(
                        wheel,
                        records,
                        init_name,
                        b'"""Bundled GEAP vector index data."""\n',
                    )

        metadata = (
            "Metadata-Version: 2.1\n"
            f"Name: {WHEEL_DISTRIBUTION}\n"
            f"Version: {WHEEL_VERSION}\n"
            "Summary: GEAP ADK agent deployment package\n"
        ).encode()
        wheel_metadata = (
            "Wheel-Version: 1.0\n"
            "Generator: POC_GEAP deploy.py\n"
            "Root-Is-Purelib: true\n"
            "Tag: py3-none-any\n"
        ).encode()
        _write_wheel_file(wheel, records, f"{dist_info}/METADATA", metadata)
        _write_wheel_file(wheel, records, f"{dist_info}/WHEEL", wheel_metadata)

        record_path = f"{dist_info}/RECORD"
        record_rows = [*records, (record_path, "", "")]
        record_lines = []
        for row in record_rows:
            output = __import__("io").StringIO()
            writer = csv.writer(output)
            writer.writerow(row)
            record_lines.append(output.getvalue().strip("\r\n"))
        wheel.writestr(record_path, "\n".join(record_lines) + "\n")

    return wheel_path


def prepare_extra_packages() -> tuple[list[str], list[str]]:
    wheel_path = build_deployment_wheel()
    wheel_requirement = str(wheel_path.relative_to(ROOT))
    return [wheel_requirement], [*BASE_REQUIREMENTS, wheel_requirement]


def deploy_one(name: str) -> str:
    pkg = AGENT_PACKAGES[name]
    root_agent = importlib.import_module(f"{pkg}.agent").root_agent
    extra_packages, requirements = prepare_extra_packages()
    remote = agent_engines.create(
        agent_engine=root_agent,
        requirements=requirements,
        extra_packages=extra_packages,
        env_vars=deployment_env(),
        display_name=f"geap-{name}-orchestrator",
        description=f"GEAP {name} orchestrator (multi-agent).",
    )
    return remote.resource_name


def main(names: list[str]) -> None:
    load_dotenv()
    project = os.environ["GOOGLE_CLOUD_PROJECT"]
    location = os.environ.get(
        "AGENT_ENGINE_LOCATION", os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    )
    validate_deploy_inputs()
    staging_bucket = ensure_bucket(project, location)
    vertexai.init(
        project=project,
        location=location,
        staging_bucket=staging_bucket,
    )
    for n in names:
        print(f"deploying {n} ...")
        rn = deploy_one(n)
        print(f"  {n} -> {rn}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--agents", nargs="+", default=list(AGENT_PACKAGES), choices=AGENT_PACKAGES
    )
    args = ap.parse_args()
    main(args.agents)
