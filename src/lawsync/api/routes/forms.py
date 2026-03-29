"""Form filling agent endpoints."""
import logging
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from lawsync.api.deps import get_db_session
from lawsync.models.schemas import FormFillRequest, FormSubmissionResponse
from lawsync.models.domain import FormSubmissionStatus
from lawsync.db.repository import save_form_submission, get_form_submissions

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/forms", tags=["forms"])


@router.post("/fill", response_model=FormSubmissionResponse, summary="Fill a Google Form via AI agent")
async def fill_form(
    request: FormFillRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Fill a Google Form using the Gemini Computer Use agent.
    Set confirm=true to actually submit the form (default: fills but does not submit).
    """
    from lawsync.agents.form_agent import FormFillingAgent
    agent = FormFillingAgent()
    submission = agent.fill_form(
        form_url=request.form_url,
        field_values=request.field_values,
        confirm=request.confirm,
    )
    await save_form_submission(db, submission)
    return FormSubmissionResponse(
        id=submission.id,
        form_url=submission.form_url,
        status=submission.status,
        screenshot_b64=submission.screenshot_b64,
        submitted_at=submission.submitted_at,
        error_message=submission.error_message,
    )


@router.get("/submissions", response_model=list[FormSubmissionResponse], summary="List past form submissions")
async def list_submissions(
    limit: int = 50,
    db: AsyncSession = Depends(get_db_session),
):
    subs = await get_form_submissions(db, limit=limit)
    return [
        FormSubmissionResponse(
            id=s.id,
            form_url=s.form_url,
            status=FormSubmissionStatus(s.status),
            screenshot_b64=s.screenshot_b64,
            submitted_at=s.submitted_at,
            error_message=s.error_message,
        )
        for s in subs
    ]
