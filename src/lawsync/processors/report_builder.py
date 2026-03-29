"""
Consolidates normalized documents into a cross-county Markdown report.
"""
import logging
from datetime import datetime
from collections import defaultdict
from pathlib import Path

from lawsync.models.domain import Document, DocumentType, County, ConsolidatedReport

logger = logging.getLogger(__name__)

OUTPUTS_DIR = Path("outputs")

DOCUMENT_TYPE_LABELS = {
    DocumentType.AGENDA: "📋 Meeting Agendas",
    DocumentType.RULE_CHANGE: "⚖️ Rule Changes & Ordinances",
    DocumentType.POLICY_DOC: "📄 Policy Documents",
    DocumentType.OTHER: "📁 Other Documents",
}

COUNTY_LABELS = {
    County.SAN_FRANCISCO: "San Francisco",
    County.ALAMEDA: "Alameda",
    County.CONTRA_COSTA: "Contra Costa",
    County.SAN_MATEO: "San Mateo",
    County.SANTA_CLARA: "Santa Clara",
}


def build_cross_county_report(documents: list[Document]) -> ConsolidatedReport:
    """
    Group documents by type and county, build a structured cross-county
    Markdown comparison report.
    """
    if not documents:
        markdown = "# LawSync.io — Cross-County Legal Document Report\n\n_No documents found._\n"
        return ConsolidatedReport(
            document_count=0,
            counties_covered=[],
            markdown_content=markdown,
            document_ids=[],
        )

    # Group by type, then county
    by_type: dict[DocumentType, dict[County, list[Document]]] = defaultdict(lambda: defaultdict(list))
    counties_seen: set[County] = set()

    for doc in documents:
        by_type[doc.document_type][doc.county].append(doc)
        counties_seen.add(doc.county)

    counties_covered = sorted(counties_seen, key=lambda c: c.value)
    now = datetime.utcnow()

    lines = [
        "# LawSync.io — Cross-County Legal Document Report",
        "",
        f"**Generated:** {now.strftime('%B %d, %Y at %H:%M UTC')}",
        f"**Counties:** {', '.join(COUNTY_LABELS.get(c, c.value) for c in counties_covered)}",
        f"**Total Documents:** {len(documents)}",
        "",
        "---",
        "",
    ]

    # Summary table
    lines += [
        "## Summary",
        "",
        "| Document Type | " + " | ".join(COUNTY_LABELS.get(c, c.value) for c in counties_covered) + " | Total |",
        "|---|" + "---|" * (len(counties_covered) + 1),
    ]
    for doc_type in DocumentType:
        type_docs = by_type.get(doc_type, {})
        row_counts = [str(len(type_docs.get(c, []))) for c in counties_covered]
        total = sum(len(v) for v in type_docs.values())
        lines.append(f"| {DOCUMENT_TYPE_LABELS[doc_type]} | " + " | ".join(row_counts) + f" | **{total}** |")
    lines += ["", "---", ""]

    # Detail sections per document type
    for doc_type in DocumentType:
        type_docs = by_type.get(doc_type, {})
        if not type_docs:
            continue

        lines += [f"## {DOCUMENT_TYPE_LABELS[doc_type]}", ""]

        for county in counties_covered:
            county_docs = type_docs.get(county, [])
            if not county_docs:
                continue

            county_label = COUNTY_LABELS.get(county, county.value)
            lines += [f"### {county_label}", ""]

            for doc in county_docs:
                date_str = doc.document_date.strftime("%B %d, %Y") if doc.document_date else "Date unknown"
                lines += [
                    f"**{doc.title}**",
                    f"- 📅 {date_str}",
                    f"- 🔗 [{doc.source_url}]({doc.source_url})",
                    "",
                ]
                # Show first 500 chars of content as preview
                preview = doc.content_markdown[:500].strip()
                if len(doc.content_markdown) > 500:
                    preview += "..."
                lines += [f"> {preview}", "", "---", ""]

    markdown_content = "\n".join(lines)

    # Save to outputs/
    OUTPUTS_DIR.mkdir(exist_ok=True)
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUTS_DIR / f"report_{timestamp}.md"
    output_path.write_text(markdown_content, encoding="utf-8")
    logger.info(f"Report saved to {output_path}")

    return ConsolidatedReport(
        document_count=len(documents),
        counties_covered=counties_covered,
        markdown_content=markdown_content,
        document_ids=[doc.id for doc in documents],
    )
