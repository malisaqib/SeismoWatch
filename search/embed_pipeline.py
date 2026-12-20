"""FR-S01: index incident reports and program summaries in local ChromaDB."""

import os
from pathlib import Path
from threading import RLock

from dotenv import load_dotenv

from search.db_connector import mark_embedded, read_documents

INDEX_LOCK = RLock()


def get_collection():
    # Lazy import/model loading: a vector-store failure must not stop FastAPI startup.
    import chromadb

    load_dotenv()
    path = Path(os.environ.get("CHROMA_PATH", "./chroma_db"))
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[1] / path
    return chromadb.PersistentClient(path=str(path)).get_or_create_collection(
        name="seismowatch_pack5", metadata={"hnsw:space": "cosine"}
    )


def refresh_index(collection=None, reader=None, marker=None):
    """Upsert new/changed documents, then mark them; repeated refresh adds nothing."""
    reader = reader or read_documents
    marker = marker or mark_embedded
    with INDEX_LOCK:
        if collection is None:
            collection = get_collection()
        documents = reader()
        existing = collection.get(include=["metadatas"])
        fingerprints = {
            key: metadata.get("fingerprint")
            for key, metadata in zip(existing["ids"], existing["metadatas"] or [])
        }
        live = {doc["id"] for doc in documents}
        stale = list(set(existing["ids"]) - live)
        if stale:
            collection.delete(ids=stale)
        indexed = 0
        for doc in documents:
            if fingerprints.get(doc["id"]) != doc["metadata"]["fingerprint"]:
                collection.upsert(ids=[doc["id"]], documents=[doc["text"]],
                                  metadatas=[doc["metadata"]])
                marker(doc)
                indexed += 1
            elif doc["embedded_at"] is None:
                # Recover if vector write succeeded but the MySQL timestamp failed.
                marker(doc)
        return {"indexed": indexed, "removed": len(stale), "total": len(live)}
