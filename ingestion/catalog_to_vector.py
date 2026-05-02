"""Build retail catalog embeddings for local and Vertex AI Vector Search retrieval.

This module is kept as a retail-specific shortcut. The shared implementation
lives in `scripts.create_knowledge`, which builds all three domains.
"""

from __future__ import annotations

from scripts.create_knowledge import main


if __name__ == "__main__":
    main(["retail"], upload=False)
