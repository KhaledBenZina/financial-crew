"""ChromaDB client singleton and collection factory."""

import os
from pathlib import Path

import chromadb

_client: chromadb.ClientAPI | None = None

COLLECTION_NAMES = [
    "portfolio_state",
    "trade_ledger",
    "research_reports",
    "macro_snapshots",
    "ic_memos",
]


def get_client() -> chromadb.ClientAPI:
    """Return a persistent ChromaDB client (singleton)."""
    global _client
    if _client is None:
        storage_dir = os.getenv("CREWAI_STORAGE_DIR", "./data/chromadb")
        path = Path(storage_dir)
        path.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(path))
    return _client


def get_collection(name: str) -> chromadb.Collection:
    """Get or create a named collection."""
    if name not in COLLECTION_NAMES:
        raise ValueError(f"Unknown collection: {name}. Must be one of {COLLECTION_NAMES}")
    return get_client().get_or_create_collection(name=name)


def reset_client() -> None:
    """Reset the singleton (useful for testing)."""
    global _client
    _client = None
