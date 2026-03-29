"""Pydantic v2 domain models for LawSync.io."""

from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
import uuid


class DocumentType(str, Enum):
    AGENDA = "agenda"
    RULE_CHANGE = "rule_change"
    POLICY_DOC = "policy_doc"
    OTHER = "other"


class County(str, Enum):
    SAN_FRANCISCO = "san_francisco"
    ALAMEDA = "alameda"
    CONTRA_COSTA = "contra_costa"
    SAN_MATEO = "san_mateo"
    SANTA_CLARA = "santa_clara"


class ExtractedContent(BaseModel):
    """Raw content extracted by the scraper agent before normalization."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    county: County
    source_url: str
    raw_html: Optional[str] = None
    raw_text: Optional[str] = None
    pdf_url: Optional[str] = None
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


class Document(BaseModel):
    """Normalized, structured legal document."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    county: County
    document_type: DocumentType
    title: str
    content_markdown: str
    source_url: str
    document_date: Optional[datetime] = None
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
    normalized_at: datetime = Field(default_factory=datetime.utcnow)
    tags: list[str] = Field(default_factory=list)


class ConsolidatedReport(BaseModel):
    """Cross-county comparison report."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    document_count: int
    counties_covered: list[County]
    markdown_content: str
    document_ids: list[str] = Field(default_factory=list)


class ScrapingRunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ScrapingRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    county: Optional[County] = None  # None = all counties
    status: ScrapingRunStatus = ScrapingRunStatus.PENDING
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    documents_extracted: int = 0
    error_message: Optional[str] = None


class FormSubmissionStatus(str, Enum):
    PENDING_CONFIRMATION = "pending_confirmation"
    SUBMITTED = "submitted"
    FAILED = "failed"


class FormSubmission(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    form_url: str
    field_values: dict[str, str]
    status: FormSubmissionStatus = FormSubmissionStatus.PENDING_CONFIRMATION
    screenshot_b64: Optional[str] = None
    submitted_at: Optional[datetime] = None
    error_message: Optional[str] = None
