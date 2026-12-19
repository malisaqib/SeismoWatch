"""FR-S02: find relevant, current passages using semantic similarity."""

import json

from search.db_connector import date_number, read_documents
from search.embed_pipeline import INDEX_LOCK, get_collection


def retrieve(question, disaster_id=None, district=None, date_from=None, date_to=None,
             limit=5, collection=None, reader=None):
    reader = reader or read_documents
    with INDEX_LOCK:
        # Ground eligible IDs in current MySQL records; exclude stale vectors.
        sources = {}
        for doc in reader():
            meta = doc["metadata"]
            if disaster_id is not None and meta["disaster_id"] != disaster_id:
                continue
            if district and district.strip().casefold() not in {
                place.casefold() for place in json.loads(meta["districts"])
            }:
                continue
            if date_from and meta["date"] < date_number(date_from):
                continue
            if date_to and meta["date"] > date_number(date_to):
                continue
            sources[doc["id"]] = doc
        if not sources:
            return []
        if collection is None:
            collection = get_collection()
        current = collection.get(ids=list(sources), include=["metadatas"])
        eligible = [
            key for key, meta in zip(current["ids"], current["metadatas"] or [])
            if meta.get("fingerprint") == sources[key]["metadata"]["fingerprint"]
        ]
        if not eligible:
            return []
        result = collection.query(
            query_texts=[question], n_results=min(limit, len(eligible)),
            where={"fingerprint": {"$in": [
                sources[key]["metadata"]["fingerprint"] for key in eligible
            ]}}, include=["distances"],
        )
        return [
            {"id": key, "text": sources[key]["text"], "metadata": sources[key]["metadata"],
             "distance": distance}
            for key, distance in zip(result["ids"][0], result["distances"][0])
            if key in eligible and distance <= 0.85
        ]
