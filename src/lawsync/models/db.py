"""SQLAlchemy ORM models using DeclarativeBase."""

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Text, DateTime, Integer, JSON
from datetime import datetime


class Base(DeclarativeBase):
    pass


class DocumentDB(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    county: Mapped[str] = mapped_column(String, index=True)
    document_type: Mapped[str] = mapped_column(String, index=True)
    title: Mapped[str] = mapped_column(String)
    content_markdown: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(String)
    document_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime)
    normalized_at: Mapped[datetime] = mapped_column(DateTime)
    tags: Mapped[list] = mapped_column(JSON, default=list)


class ScrapingRunDB(Base):
    __tablename__ = "scraping_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    county: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    documents_extracted: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class ConsolidatedReportDB(Base):
    __tablename__ = "consolidated_reports"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime)
    document_count: Mapped[int] = mapped_column(Integer)
    counties_covered: Mapped[list] = mapped_column(JSON)
    markdown_content: Mapped[str] = mapped_column(Text)
    document_ids: Mapped[list] = mapped_column(JSON)


class FormSubmissionDB(Base):
    __tablename__ = "form_submissions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    form_url: Mapped[str] = mapped_column(String)
    field_values: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String)
    screenshot_b64: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
