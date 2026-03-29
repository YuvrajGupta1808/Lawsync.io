"""CRUD helpers using async SQLAlchemy sessions."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional
from lawsync.models.db import DocumentDB, ScrapingRunDB, ConsolidatedReportDB, FormSubmissionDB
from lawsync.models.domain import Document, ScrapingRun, ConsolidatedReport, FormSubmission


async def save_document(session: AsyncSession, doc: Document) -> DocumentDB:
    db_doc = DocumentDB(
        id=doc.id,
        county=doc.county.value,
        document_type=doc.document_type.value,
        title=doc.title,
        content_markdown=doc.content_markdown,
        source_url=doc.source_url,
        document_date=doc.document_date,
        extracted_at=doc.extracted_at,
        normalized_at=doc.normalized_at,
        tags=doc.tags,
    )
    session.add(db_doc)
    await session.commit()
    return db_doc


async def get_documents(
    session: AsyncSession,
    county: Optional[str] = None,
    doc_type: Optional[str] = None,
    limit: int = 100,
) -> list[DocumentDB]:
    stmt = select(DocumentDB).order_by(desc(DocumentDB.extracted_at)).limit(limit)
    if county:
        stmt = stmt.where(DocumentDB.county == county)
    if doc_type:
        stmt = stmt.where(DocumentDB.document_type == doc_type)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def save_scraping_run(session: AsyncSession, run: ScrapingRun) -> ScrapingRunDB:
    db_run = ScrapingRunDB(
        id=run.id,
        county=run.county.value if run.county else None,
        status=run.status.value,
        started_at=run.started_at,
        completed_at=run.completed_at,
        documents_extracted=run.documents_extracted,
        error_message=run.error_message,
    )
    session.add(db_run)
    await session.commit()
    return db_run


async def update_scraping_run(
    session: AsyncSession, run_id: str, **kwargs
) -> Optional[ScrapingRunDB]:
    result = await session.execute(
        select(ScrapingRunDB).where(ScrapingRunDB.id == run_id)
    )
    db_run = result.scalar_one_or_none()
    if db_run:
        for k, v in kwargs.items():
            setattr(db_run, k, v)
        await session.commit()
    return db_run


async def get_scraping_runs(
    session: AsyncSession, limit: int = 20
) -> list[ScrapingRunDB]:
    result = await session.execute(
        select(ScrapingRunDB).order_by(desc(ScrapingRunDB.started_at)).limit(limit)
    )
    return list(result.scalars().all())


async def save_report(
    session: AsyncSession, report: ConsolidatedReport
) -> ConsolidatedReportDB:
    db_report = ConsolidatedReportDB(
        id=report.id,
        generated_at=report.generated_at,
        document_count=report.document_count,
        counties_covered=[c.value for c in report.counties_covered],
        markdown_content=report.markdown_content,
        document_ids=report.document_ids,
    )
    session.add(db_report)
    await session.commit()
    return db_report


async def get_latest_report(
    session: AsyncSession,
) -> Optional[ConsolidatedReportDB]:
    result = await session.execute(
        select(ConsolidatedReportDB)
        .order_by(desc(ConsolidatedReportDB.generated_at))
        .limit(1)
    )
    return result.scalar_one_or_none()


async def save_form_submission(
    session: AsyncSession, sub: FormSubmission
) -> FormSubmissionDB:
    db_sub = FormSubmissionDB(
        id=sub.id,
        form_url=sub.form_url,
        field_values=sub.field_values,
        status=sub.status.value,
        screenshot_b64=sub.screenshot_b64,
        submitted_at=sub.submitted_at,
        error_message=sub.error_message,
    )
    session.add(db_sub)
    await session.commit()
    return db_sub


async def get_form_submissions(
    session: AsyncSession, limit: int = 50
) -> list[FormSubmissionDB]:
    result = await session.execute(
        select(FormSubmissionDB).order_by(desc(FormSubmissionDB.id)).limit(limit)
    )
    return list(result.scalars().all())
