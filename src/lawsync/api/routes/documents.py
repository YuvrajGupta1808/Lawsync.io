"""Document listing and report endpoints."""
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from lawsync.api.deps import get_db_session
from lawsync.models.domain import DocumentType, County
from lawsync.models.schemas import DocumentResponse, ReportResponse
from lawsync.db.repository import get_documents, get_latest_report, save_report

logger = logging.getLogger(__name__)
router = APIRouter(tags=["documents"])


@router.get("/documents", response_model=list[DocumentResponse], summary="List normalized documents")
async def list_documents(
    county: County | None = None,
    doc_type: DocumentType | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db_session),
):
    docs = await get_documents(
        db,
        county=county.value if county else None,
        doc_type=doc_type.value if doc_type else None,
        limit=limit,
    )
    return [
        DocumentResponse(
            id=d.id,
            county=d.county,
            document_type=DocumentType(d.document_type),
            title=d.title,
            content_markdown=d.content_markdown,
            source_url=d.source_url,
            document_date=d.document_date,
            extracted_at=d.extracted_at,
        )
        for d in docs
    ]


@router.get("/documents/{doc_id}", response_model=DocumentResponse, summary="Get a single document")
async def get_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    from sqlalchemy import select
    from lawsync.models.db import DocumentDB
    result = await db.execute(select(DocumentDB).where(DocumentDB.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
    return DocumentResponse(
        id=doc.id,
        county=doc.county,
        document_type=DocumentType(doc.document_type),
        title=doc.title,
        content_markdown=doc.content_markdown,
        source_url=doc.source_url,
        document_date=doc.document_date,
        extracted_at=doc.extracted_at,
    )


@router.get("/reports/latest", response_model=ReportResponse, summary="Get latest consolidated report")
async def get_latest_consolidated_report(
    db: AsyncSession = Depends(get_db_session),
):
    report = await get_latest_report(db)
    if not report:
        raise HTTPException(status_code=404, detail="No reports generated yet. POST /api/v1/reports/generate first.")
    return ReportResponse(
        id=report.id,
        generated_at=report.generated_at,
        document_count=report.document_count,
        counties_covered=report.counties_covered,
        markdown_content=report.markdown_content,
    )


async def _generate_report_job(db: AsyncSession):
    """Background task: fetch all docs, build report, save to DB."""
    from lawsync.processors.report_builder import build_cross_county_report
    from lawsync.models.domain import Document, DocumentType, County
    from lawsync.models.db import DocumentDB
    from sqlalchemy import select
    from datetime import datetime

    result = await db.execute(select(DocumentDB))
    db_docs = result.scalars().all()

    docs = [
        Document(
            id=d.id,
            county=County(d.county),
            document_type=DocumentType(d.document_type),
            title=d.title,
            content_markdown=d.content_markdown,
            source_url=d.source_url,
            document_date=d.document_date,
            extracted_at=d.extracted_at,
            normalized_at=d.normalized_at,
            tags=d.tags or [],
        )
        for d in db_docs
    ]

    report = build_cross_county_report(docs)
    await save_report(db, report)
    logger.info(f"Report generated: {report.id}, {report.document_count} docs")


@router.post("/reports/generate", summary="Generate a new consolidated cross-county report")
async def generate_report(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
):
    background_tasks.add_task(_generate_report_job, db)
    return {"message": "Report generation started. Poll GET /api/v1/reports/latest shortly."}
