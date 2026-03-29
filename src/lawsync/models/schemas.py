"""FastAPI request/response schemas."""

from pydantic import BaseModel
from typing import Optional
from .domain import County, DocumentType, ScrapingRunStatus, FormSubmissionStatus
from datetime import datetime


class ScrapeRequest(BaseModel):
    county: Optional[County] = None


class ScrapeResponse(BaseModel):
    run_id: str
    status: ScrapingRunStatus
    message: str


class ScrapingRunResponse(BaseModel):
    id: str
    county: Optional[str]
    status: ScrapingRunStatus
    started_at: datetime
    completed_at: Optional[datetime]
    documents_extracted: int
    error_message: Optional[str]


class DocumentResponse(BaseModel):
    id: str
    county: str
    document_type: DocumentType
    title: str
    content_markdown: str
    source_url: str
    document_date: Optional[datetime]
    extracted_at: datetime


class ReportResponse(BaseModel):
    id: str
    generated_at: datetime
    document_count: int
    counties_covered: list[str]
    markdown_content: str


class FormFillRequest(BaseModel):
    form_url: str
    field_values: dict[str, str]
    confirm: bool = False


class FormSubmissionResponse(BaseModel):
    id: str
    form_url: str
    status: FormSubmissionStatus
    screenshot_b64: Optional[str]
    submitted_at: Optional[datetime]
    error_message: Optional[str]
