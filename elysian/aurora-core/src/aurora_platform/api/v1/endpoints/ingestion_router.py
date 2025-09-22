# src/aurora_platform/api/v1/endpoints/ingestion_router.py

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, validator

from aurora_platform.modules.rag.orchestrator import AuroraIngestionOrchestrator

router = APIRouter(prefix="/ingest", tags=["ingestion"])


class IngestRequest(BaseModel):
    """Schema for document ingestion requests."""

    content: str = Field(..., min_length=1, max_length=1000000, description="Document content")
    document_type: Optional[str] = Field(
        "text", regex=r"^[a-zA-Z0-9_-]+$", description="Document type"
    )
    metadata: Optional[Dict[str, Any]] = Field(None, description="Document metadata")

    @validator("content")
    def validate_content(cls, v):
        if not v or not v.strip():
            raise ValueError("Content cannot be empty")
        return v.strip()

    @validator("document_type")
    def validate_document_type(cls, v):
        allowed_types = {"text", "pdf", "docx", "html", "markdown"}
        if v and v not in allowed_types:
            raise ValueError(f"Document type must be one of: {allowed_types}")
        return v

    @validator("metadata")
    def validate_metadata(cls, v):
        if v and len(v) > 50:
            raise ValueError("Metadata cannot have more than 50 keys")
        return v


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
async def ingest_document(request: IngestRequest):
    """
    Ingest a document into the RAG system.

    Args:
        request: Document ingestion request containing content and metadata

    Returns:
        Dictionary with ingestion result
    """
    try:
        orchestrator = AuroraIngestionOrchestrator()

        document_data = {
            "content": request.content,
            "document_type": request.document_type,
            "metadata": request.metadata or {},
        }

        result = await orchestrator.ingest_document(document_data)
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid document data: {str(e)}",
        )
    except ConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable",
        )
    except Exception as e:
        # Log do erro para auditoria
        import logging

        logger = logging.getLogger(__name__)
        logger.error(f"Unexpected error in document ingestion: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during document ingestion",
        )
