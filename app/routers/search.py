"""FR-S01 to FR-S04: refresh and query the independent search layer."""

import logging
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.current_user import CurrentUserId
from search.embed_pipeline import refresh_index
from search.generator import generate_answer
from search.retriever import retrieve

router = APIRouter(prefix="/search", tags=["Semantic search"])
logger = logging.getLogger(__name__)


class SearchInput(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    disaster_id: int | None = Field(default=None, gt=0)
    district: str | None = Field(default=None, max_length=100)
    date_from: date | None = None
    date_to: date | None = None


@router.post("/refresh")
def refresh(user_id: CurrentUserId):
    try:
        return refresh_index()
    except Exception:
        logger.exception("Search index refresh failed")
        raise HTTPException(503, "Search index is unavailable. Check MySQL, ChromaDB and the server logs.")


@router.post("/ask")
def ask(data: SearchInput):
    question = data.question.strip()
    if not question:
        raise HTTPException(422, "Enter a question.")
    if data.date_from and data.date_to and data.date_from > data.date_to:
        raise HTTPException(422, "Start date must not be after end date.")
    try:
        passages = retrieve(question, data.disaster_id, data.district,
                            data.date_from, data.date_to)
        return generate_answer(question, passages)
    except Exception:
        logger.exception("Semantic search failed")
        raise HTTPException(503, "Search is unavailable. Refresh the index and check your Groq API key and server logs.")
