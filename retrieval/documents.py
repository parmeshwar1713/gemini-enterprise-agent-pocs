from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / "knowledge"


def _chunk_text(text: str, *, max_chars: int = 1200, overlap: int = 160) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
            continue
        if current:
            chunks.append(current)
            current = current[-overlap:] + "\n\n" + paragraph if overlap else paragraph
        else:
            chunks.append(paragraph[:max_chars])
            current = paragraph[max_chars - overlap :]
    if current:
        chunks.append(current)
    return chunks


def load_retail_documents() -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    catalog = KNOWLEDGE / "retail" / "catalog.jsonl"
    for line in catalog.read_text().splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        struct = item.get("structData", {})
        sku = struct.get("sku") or item.get("id")
        title = struct.get("title") or sku
        docs.append(
            {
                "id": f"retail:{sku}",
                "domain": "retail",
                "source": str(catalog.relative_to(ROOT)),
                "title": title,
                "sku": sku,
                "text": item.get("content", ""),
                "metadata": struct,
            }
        )
    return docs


def load_text_documents(domain: str) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for path in sorted((KNOWLEDGE / domain).glob("*.txt")):
        text = path.read_text()
        for idx, chunk in enumerate(_chunk_text(text), start=1):
            docs.append(
                {
                    "id": f"{domain}:{path.stem}:{idx}",
                    "domain": domain,
                    "source": str(path.relative_to(ROOT)),
                    "title": path.stem.replace("_", " ").title(),
                    "section": idx,
                    "text": chunk,
                    "metadata": {"file": path.name, "chunk": idx},
                }
            )
    return docs


def load_domain_documents(domain: str) -> list[dict[str, Any]]:
    if domain == "retail":
        return load_retail_documents()
    if domain in {"proptech", "manufacturing"}:
        return load_text_documents(domain)
    raise ValueError(f"unknown retrieval domain: {domain}")

