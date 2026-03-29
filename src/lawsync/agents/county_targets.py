"""County target configurations for the scraper agent."""

from dataclasses import dataclass, field
from lawsync.models.domain import County, DocumentType


@dataclass
class CountyTarget:
    county: County
    start_url: str
    scraping_prompt: str
    document_types_to_find: list[DocumentType]


COUNTY_TARGETS: dict[County, CountyTarget] = {
    County.SAN_FRANCISCO: CountyTarget(
        county=County.SAN_FRANCISCO,
        start_url="https://sfbos.org",
        scraping_prompt=(
            "Navigate the San Francisco Board of Supervisors website at sfbos.org. "
            "Find and collect: (1) current meeting agendas, (2) recently passed legislation or ordinances, "
            "(3) any policy documents or rule changes from the last 90 days. "
            "For each document found, extract the title, date, and full text or a link to the PDF. "
            "List all documents you find with their URLs."
        ),
        document_types_to_find=[DocumentType.AGENDA, DocumentType.RULE_CHANGE, DocumentType.POLICY_DOC],
    ),
    County.ALAMEDA: CountyTarget(
        county=County.ALAMEDA,
        start_url="https://www.acgov.org/board/",
        scraping_prompt=(
            "Navigate the Alameda County Board of Supervisors page. "
            "Find current and recent meeting agendas, minutes, and any new ordinances or policy changes. "
            "Extract titles, dates, and document URLs."
        ),
        document_types_to_find=[DocumentType.AGENDA, DocumentType.POLICY_DOC],
    ),
    County.CONTRA_COSTA: CountyTarget(
        county=County.CONTRA_COSTA,
        start_url="https://www.contracosta.ca.gov/5170/Board-of-Supervisors",
        scraping_prompt=(
            "Navigate the Contra Costa County Board of Supervisors page. "
            "Find meeting agendas, minutes, and recently passed ordinances or policy documents. "
            "Extract titles, dates, and document URLs."
        ),
        document_types_to_find=[DocumentType.AGENDA, DocumentType.RULE_CHANGE],
    ),
    County.SAN_MATEO: CountyTarget(
        county=County.SAN_MATEO,
        start_url="https://www.smcgov.org/board-supervisors",
        scraping_prompt=(
            "Navigate the San Mateo County Board of Supervisors page. "
            "Find recent meeting agendas, approved minutes, and policy documents. "
            "Extract titles, dates, and document URLs."
        ),
        document_types_to_find=[DocumentType.AGENDA, DocumentType.POLICY_DOC],
    ),
    County.SANTA_CLARA: CountyTarget(
        county=County.SANTA_CLARA,
        start_url="https://www.sccgov.org/sites/bos/Pages/bos.aspx",
        scraping_prompt=(
            "Navigate the Santa Clara County Board of Supervisors page. "
            "Find current meeting agendas, recently passed ordinances, and county policy documents. "
            "Extract titles, dates, and document URLs."
        ),
        document_types_to_find=[DocumentType.AGENDA, DocumentType.RULE_CHANGE, DocumentType.POLICY_DOC],
    ),
}
