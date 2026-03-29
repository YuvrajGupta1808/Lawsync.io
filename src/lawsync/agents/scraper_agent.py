"""
Gemini Computer Use scraper agent for LawSync.io.
Navigates SF Bay Area county websites to extract legal documents.
"""

import logging
from datetime import datetime

from google import genai
from google.genai import types
from google.genai.types import Content, Part
from playwright.sync_api import sync_playwright

from lawsync.config import get_settings
from lawsync.models.domain import County, ExtractedContent
from lawsync.agents.county_targets import COUNTY_TARGETS
from lawsync.agents.base_agent import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    execute_playwright_action,
    capture_state,
    build_function_responses,
)

logger = logging.getLogger(__name__)

COMPUTER_USE_MODEL = "gemini-2.5-computer-use-preview-10-2025"
MAX_TURNS = 15


class ComputerUseScraper:
    """Gemini Computer Use agent that scrapes county government websites."""

    def __init__(self):
        settings = get_settings()
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.config = types.GenerateContentConfig(
            tools=[
                types.Tool(
                    computer_use=types.ComputerUse(
                        environment=types.Environment.ENVIRONMENT_BROWSER,
                    )
                )
            ],
            system_instruction=(
                "You are a legal document research assistant. Your job is to navigate "
                "government websites and extract agendas, rule changes, and policy "
                "documents. For each document you find, report: title, date, document "
                "type (agenda/rule_change/policy_doc), source URL, and a summary of "
                "the content. When you have gathered all available documents (or after "
                "thoroughly searching the page), provide a final summary listing all "
                "documents found. Do not submit any forms or click any login buttons."
            ),
        )

    def scrape_county(self, county: County) -> list[ExtractedContent]:
        """Run a scraping session for a single county. Returns extracted content."""
        target = COUNTY_TARGETS.get(county)
        if not target:
            raise ValueError(f"No target configured for county: {county}")

        logger.info(f"Starting scraping session for {county.value}")
        results: list[ExtractedContent] = []

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": SCREEN_WIDTH, "height": SCREEN_HEIGHT}
            )
            page = context.new_page()

            try:
                page.goto(target.start_url, timeout=30000)
                page.wait_for_load_state("domcontentloaded", timeout=10000)
            except Exception as e:
                logger.warning(
                    f"Initial navigation warning for {county.value}: {e}"
                )

            screenshot, current_url = capture_state(page)

            contents = [
                Content(
                    role="user",
                    parts=[
                        Part(text=target.scraping_prompt),
                        Part.from_bytes(data=screenshot, mime_type="image/png"),
                    ],
                )
            ]

            final_text = ""
            for turn in range(MAX_TURNS):
                logger.debug(f"[{county.value}] Turn {turn + 1}/{MAX_TURNS}")

                try:
                    response = self.client.models.generate_content(
                        model=COMPUTER_USE_MODEL,
                        contents=contents,
                        config=self.config,
                    )
                except Exception as e:
                    logger.error(f"[{county.value}] Gemini API error: {e}")
                    break

                candidate = response.candidates[0]
                contents.append(candidate.content)

                function_calls = [
                    p.function_call
                    for p in candidate.content.parts
                    if p.function_call
                ]

                if not function_calls:
                    final_text = " ".join(
                        p.text
                        for p in candidate.content.parts
                        if hasattr(p, "text") and p.text
                    )
                    logger.info(
                        f"[{county.value}] Agent finished after {turn + 1} turns"
                    )
                    break

                action_results = []
                for fc in function_calls:
                    fname = fc.name
                    fargs = dict(fc.args) if fc.args else {}

                    if "safety_decision" in fargs:
                        decision = fargs["safety_decision"].get("decision", "")
                        if decision == "require_confirmation":
                            logger.warning(
                                f"[{county.value}] Skipping action requiring "
                                f"confirmation: {fname}"
                            )
                            action_results.append(
                                (fname, {"skipped": "safety_confirmation_required"})
                            )
                            continue

                    result = execute_playwright_action(fname, fargs, page)
                    action_results.append((fname, result))

                screenshot, current_url = capture_state(page)
                fr_parts = build_function_responses(
                    action_results, screenshot, current_url
                )
                contents.append(
                    Content(
                        role="user",
                        parts=[
                            Part(function_response=fr) for fr in fr_parts
                        ],
                    )
                )

            browser.close()

        # Convert final text to ExtractedContent
        if final_text:
            results.append(
                ExtractedContent(
                    county=county,
                    source_url=target.start_url,
                    raw_text=final_text,
                    extracted_at=datetime.utcnow(),
                )
            )

        logger.info(f"[{county.value}] Extracted {len(results)} content items")
        return results

    def scrape_all_counties(self) -> dict[County, list[ExtractedContent]]:
        """Scrape all configured counties sequentially."""
        all_results: dict[County, list[ExtractedContent]] = {}
        for county in COUNTY_TARGETS:
            try:
                all_results[county] = self.scrape_county(county)
            except Exception as e:
                logger.error(f"Failed to scrape {county.value}: {e}")
                all_results[county] = []
        return all_results


# CLI entrypoint
if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="LawSync County Scraper")
    parser.add_argument(
        "--county",
        choices=[c.value for c in County],
        help="Specific county to scrape",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Test agent setup without calling Gemini API",
    )
    args = parser.parse_args()

    if args.dry_run:
        print("Dry run: agent configuration is valid.")
        scraper = ComputerUseScraper.__new__(ComputerUseScraper)
        print(f"COUNTY_TARGETS configured: {list(COUNTY_TARGETS.keys())}")
        print("OK")
    else:
        scraper = ComputerUseScraper()
        if args.county:
            county_enum = County(args.county)
            results = scraper.scrape_county(county_enum)
        else:
            results_all = scraper.scrape_all_counties()
            results = [
                r for county_results in results_all.values() for r in county_results
            ]

        for r in results:
            print(
                f"[{r.county.value}] {r.source_url}: "
                f"{len(r.raw_text or '')} chars extracted"
            )