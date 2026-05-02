"""Retrieval adapters for GEAP.

The public agent tools call this package instead of depending on managed
retrieval helpers directly. The default backend is a local vector index
generated with the Google Gen AI SDK; production can switch to Vertex AI
Vector Search.
"""
