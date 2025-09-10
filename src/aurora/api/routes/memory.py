from __future__ import annotations

from fastapi import APIRouter

from aurora.memory.models import AskRequest, AskResponse, IngestedDocument
from aurora.memory.rag_pipeline import ask, index_document

router = APIRouter(tags=["memory"])


@router.post("/api/v1/memory/ask", response_model=AskResponse)
def memory_ask(request: AskRequest) -> AskResponse:
    return ask(request)


@router.post("/api/v1/memory/index")
def memory_index(doc: IngestedDocument):
    index_document(doc)
    return {"status": "indexed", "doc_id": doc.doc_id}
