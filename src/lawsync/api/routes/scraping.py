"""Scraping trigger and status endpoints."""
import logging
from datetime import datetime
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from lawsync.api.deps import get_db_session
from lawsync.models.domain import County, ScrapingRun, ScrapingRunStatus
from lawsync.models.schemas import ScrapeRequest, ScrapeResponse, ScrapingRunResponse
from lawsync.db.repository import save_scraping_run, get_scraping_runs, update_scraping_run

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/scrape", tags=["scraping"])


async def _run_scraping_job(run_id: str, county: County | None, db: AsyncSession):
    """Background task: runs the scraper and saves results."""
    from lawsync.agents.scraper_agent import ComputerUseScraper
    from lawsync.processors.normalizer import DocumentNormalizer
    from lawsync.db.repository import save_document

    await update_scraping_run(db, run_id, status=ScrapingRunStatus.RUNNING.value)

    try:
        scraper = ComputerUseScraper()
        normalizer = DocumentNormalizer()
        doc_count = 0

        if county:
            raw_results = scraper.scrape_county(county)
        else:
            all_results = scraper.scrape_all_counties()
            raw_results = [r for results in all_results.values() for r in results]

        documents = normalizer.normalize_batch(raw_results)
        for doc in documents:
            await save_document(db, doc)
            doc_count += 1

        await update_scraping_run(
            db, run_id,
            status=ScrapingRunStatus.COMPLETED.value,
            completed_at=datetime.utcnow(),
            documents_extracted=doc_count,
        )
        logger.info(f"Scraping run {run_id} completed: {doc_count} documents")

    except Exception as e:
        logger.error(f"Scraping run {run_id} failed: {e}")
        await update_scraping_run(
            db, run_id,
            status=ScrapingRunStatus.FAILED.value,
            completed_at=datetime.utcnow(),
            error_message=str(e),
        )


@router.post("", response_model=ScrapeResponse, summary="Trigger scraping for all counties")
async def trigger_scrape_all(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
):
    run = ScrapingRun()
    await save_scraping_run(db, run)
    background_tasks.add_task(_run_scraping_job, run.id, None, db)
    return ScrapeResponse(run_id=run.id, status=run.status, message="Scraping started for all counties")


@router.post("/{county}", response_model=ScrapeResponse, summary="Trigger scraping for a single county")
async def trigger_scrape_county(
    county: County,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
):
    run = ScrapingRun(county=county)
    await save_scraping_run(db, run)
    background_tasks.add_task(_run_scraping_job, run.id, county, db)
    return ScrapeResponse(run_id=run.id, status=run.status, message=f"Scraping started for {county.value}")


@router.get("/runs", response_model=list[ScrapingRunResponse], summary="List all scraping runs")
async def list_scraping_runs(
    limit: int = 20,
    db: AsyncSession = Depends(get_db_session),
):
    runs = await get_scraping_runs(db, limit=limit)
    return [
        ScrapingRunResponse(
            id=r.id,
            county=r.county,
            status=ScrapingRunStatus(r.status),
            started_at=r.started_at,
            completed_at=r.completed_at,
            documents_extracted=r.documents_extracted,
            error_message=r.error_message,
        )
        for r in runs
    ]


@router.get("/{run_id}", response_model=ScrapingRunResponse, summary="Get scraping run status")
async def get_scraping_run(
    run_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    from sqlalchemy import select
    from lawsync.models.db import ScrapingRunDB
    result = await db.execute(select(ScrapingRunDB).where(ScrapingRunDB.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail=f"Scraping run {run_id} not found")
    return ScrapingRunResponse(
        id=run.id,
        county=run.county,
        status=ScrapingRunStatus(run.status),
        started_at=run.started_at,
        completed_at=run.completed_at,
        documents_extracted=run.documents_extracted,
        error_message=run.error_message,
    )
