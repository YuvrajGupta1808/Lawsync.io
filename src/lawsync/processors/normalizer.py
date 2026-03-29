"""
Document normalizer: converts raw ExtractedContent into structured Documents.
"""
import re
import logging
from datetime import datetime
from typing import Optional

from dateutil import parser as dateutil_parser
from markdownify import markdownify

from lawsync.models.domain import (
    ExtractedContent, Document, DocumentType, County
)

logger = logging.getLogger(__name__)

# Keywords used to detect document type from text
DOCUMENT_TYPE_KEYWORDS: dict[DocumentType, list[str]] = {
    DocumentType.AGENDA: ["agenda", "meeting agenda", "board agenda", "public hearing", "notice of meeting"],
    DocumentType.RULE_CHANGE: ["ordinance", "rule change", "amendment", "regulation", "adopted", "resolution", "enact"],
    DocumentType.POLICY_DOC: ["policy", "guidelines", "procedure", "directive", "framework", "program"],
}


class DocumentNormalizer:
    """Normalizes raw ExtractedContent into structured Document objects."""

    def detect_document_type(self, text: str) -> DocumentType:
        """Infer document type from text content using keyword matching."""
        text_lower = text.lower()
        scores: dict[DocumentType, int] = {dt: 0 for dt in DocumentType}
        for doc_type, keywords in DOCUMENT_TYPE_KEYWORDS.items():
            for kw in keywords:
                scores[doc_type] += text_lower.count(kw)
        best = max(scores, key=lambda k: scores[k])
        return best if scores[best] > 0 else DocumentType.OTHER

    def extract_title(self, text: str) -> str:
        """Extract a title from the first non-empty line or first sentence."""
        lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
        if lines:
            title = lines[0][:120]
            return title.rstrip(".,;:")
        return "Untitled Document"

    def extract_date(self, text: str) -> Optional[datetime]:
        """Try to extract a date from the text."""
        date_patterns = [
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            r'\b\d{4}-\d{2}-\d{2}\b',
        ]
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return dateutil_parser.parse(match.group(), fuzzy=True)
                except Exception:
                    continue
        return None

    def html_to_markdown(self, html: str) -> str:
        """Convert HTML to clean Markdown."""
        md = markdownify(html, heading_style="ATX", strip=["script", "style", "nav", "footer"])
        # Collapse excessive blank lines
        md = re.sub(r'\n{3,}', '\n\n', md)
        return md.strip()

    def normalize(self, raw: ExtractedContent) -> Document:
        """Convert raw ExtractedContent into a normalized Document."""
        if raw.raw_html:
            content_markdown = self.html_to_markdown(raw.raw_html)
        elif raw.raw_text:
            content_markdown = raw.raw_text.strip()
        else:
            content_markdown = f"[No content extracted from {raw.source_url}]"

        doc_type = self.detect_document_type(content_markdown)
        title = self.extract_title(content_markdown)
        doc_date = self.extract_date(content_markdown)

        return Document(
            county=raw.county,
            document_type=doc_type,
            title=title,
            content_markdown=content_markdown,
            source_url=raw.source_url,
            document_date=doc_date,
            extracted_at=raw.extracted_at,
            normalized_at=datetime.utcnow(),
        )

    def normalize_batch(self, raws: list[ExtractedContent]) -> list[Document]:
        """Normalize a batch of raw content items."""
        docs = []
        for raw in raws:
            try:
                docs.append(self.normalize(raw))
            except Exception as e:
                logger.warning(f"Failed to normalize content from {raw.source_url}: {e}")
        return docs
