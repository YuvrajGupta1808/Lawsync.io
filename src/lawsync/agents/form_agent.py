"""
Google Form–filling agent using Gemini Computer Use.
Navigates to a Google Form URL and fills fields autonomously.
Does NOT auto-submit — requires explicit confirm=True.
"""
import base64
import logging
from datetime import datetime
from typing import Optional

from google import genai
from google.genai import types
from google.genai.types import Content, Part
from playwright.sync_api import sync_playwright

from lawsync.config import get_settings
from lawsync.models.domain import FormSubmission, FormSubmissionStatus
from lawsync.agents.base_agent import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    execute_playwright_action,
    capture_state,
    build_function_responses,
)

logger = logging.getLogger(__name__)

COMPUTER_USE_MODEL = "gemini-2.5-computer-use-preview-10-2025"
MAX_TURNS = 20


class FormFillingAgent:
    """
    Uses Gemini Computer Use to fill Google Forms.

    Safety contract:
    - Will navigate and fill all fields
    - Will NOT click Submit unless confirm=True is explicitly passed
    - Always returns a screenshot of the filled form before any submission
    """

    def __init__(self):
        settings = get_settings()
        self.client = genai.Client(api_key=settings.gemini_api_key)

    def _build_config(self) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            tools=[
                types.Tool(
                    computer_use=types.ComputerUse(
                        environment=types.Environment.ENVIRONMENT_BROWSER,
                    )
                )
            ],
            system_instruction=(
                "You are a form-filling assistant. Your job is to navigate to a Google Form URL "
                "and fill in the specified fields with the provided values. "
                "IMPORTANT RULES:\n"
                "1. Fill each field exactly as specified — do not change the values.\n"
                "2. Use the field label to locate the correct input.\n"
                "3. Do NOT click the Submit or Send button under any circumstances.\n"
                "4. After filling all fields, take a screenshot to confirm they are filled.\n"
                "5. When all fields are filled, respond with a summary: list each field and its filled value.\n"
                "6. If a field cannot be found, report it clearly in your summary."
            ),
        )

    def fill_form(
        self,
        form_url: str,
        field_values: dict[str, str],
        confirm: bool = False,
    ) -> FormSubmission:
        """
        Navigate to form_url, fill all fields in field_values.

        Args:
            form_url: URL of the Google Form
            field_values: dict mapping field label -> value to fill
            confirm: if True, submits the form after filling. Default False (safe mode).

        Returns:
            FormSubmission with status and base64 screenshot of filled form.
        """
        submission = FormSubmission(
            form_url=form_url,
            field_values=field_values,
            status=FormSubmissionStatus.PENDING_CONFIRMATION,
        )

        config = self._build_config()

        # Build the filling prompt
        fields_str = "\n".join(
            f'- "{label}": "{value}"' for label, value in field_values.items()
        )
        filling_prompt = (
            f"Navigate to this Google Form: {form_url}\n\n"
            f"Fill in the following fields:\n{fields_str}\n\n"
            "After filling all fields, confirm each one is filled correctly. "
            "Do NOT click the Submit button."
        )

        screenshot_b64: Optional[str] = None
        error_message: Optional[str] = None

        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={"width": SCREEN_WIDTH, "height": SCREEN_HEIGHT}
                )
                page = context.new_page()

                # Navigate to form
                try:
                    page.goto(form_url, timeout=30000)
                    page.wait_for_load_state("domcontentloaded", timeout=10000)
                except Exception as e:
                    logger.warning(f"Form navigation warning: {e}")

                # Initial screenshot
                screenshot, current_url = capture_state(page)

                contents = [
                    Content(
                        role="user",
                        parts=[
                            Part(text=filling_prompt),
                            Part.from_bytes(data=screenshot, mime_type="image/png"),
                        ],
                    )
                ]

                for turn in range(MAX_TURNS):
                    logger.debug(f"[FormAgent] Turn {turn + 1}/{MAX_TURNS}")

                    try:
                        response = self.client.models.generate_content(
                            model=COMPUTER_USE_MODEL,
                            contents=contents,
                            config=config,
                        )
                    except Exception as e:
                        logger.error(f"[FormAgent] Gemini API error: {e}")
                        error_message = str(e)
                        break

                    candidate = response.candidates[0]
                    contents.append(candidate.content)

                    function_calls = [
                        p.function_call
                        for p in candidate.content.parts
                        if p.function_call
                    ]

                    if not function_calls:
                        # Agent is done filling — capture final screenshot
                        screenshot, _ = capture_state(page)
                        screenshot_b64 = base64.b64encode(screenshot).decode("utf-8")
                        logger.info("[FormAgent] Form filling complete")
                        break

                    # Execute actions
                    action_results = []
                    for fc in function_calls:
                        fname = fc.name
                        fargs = dict(fc.args) if fc.args else {}

                        # Safety guard: skip require_confirmation actions
                        if "safety_decision" in fargs:
                            decision = fargs["safety_decision"].get("decision", "")
                            if decision == "require_confirmation":
                                logger.warning(
                                    f"[FormAgent] Skipping safety-flagged action: {fname}"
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

                # Handle confirmation / submission
                if confirm and not error_message:
                    submission = self._submit_form(page, submission, screenshot_b64)
                else:
                    submission.status = FormSubmissionStatus.PENDING_CONFIRMATION

                browser.close()

        except Exception as e:
            logger.error(f"[FormAgent] Fatal error: {e}")
            submission.status = FormSubmissionStatus.FAILED
            submission.error_message = str(e)

        submission.screenshot_b64 = screenshot_b64
        if error_message and not submission.error_message:
            submission.error_message = error_message

        return submission

    def _submit_form(
        self,
        page,
        submission: FormSubmission,
        screenshot_b64: Optional[str],
    ) -> FormSubmission:
        """Click the Submit button after user confirmation."""
        logger.info("[FormAgent] confirm=True — attempting form submission")
        try:
            if screenshot_b64:
                screenshot_bytes = base64.b64decode(screenshot_b64)
            else:
                screenshot_bytes, _ = capture_state(page)

            submit_prompt = (
                "The user has confirmed they want to submit the form. "
                "Click the Submit or Send button now to complete the submission."
            )
            submit_contents: list[Content] = [
                Content(
                    role="user",
                    parts=[
                        Part(text=submit_prompt),
                        Part.from_bytes(data=screenshot_bytes, mime_type="image/png"),
                    ],
                )
            ]

            submit_config = types.GenerateContentConfig(
                tools=[
                    types.Tool(
                        computer_use=types.ComputerUse(
                            environment=types.Environment.ENVIRONMENT_BROWSER,
                        )
                    )
                ],
            )

            for _ in range(5):
                r = self.client.models.generate_content(
                    model=COMPUTER_USE_MODEL,
                    contents=submit_contents,
                    config=submit_config,
                )
                cand = r.candidates[0]
                submit_contents.append(cand.content)
                fcs = [
                    p.function_call for p in cand.content.parts if p.function_call
                ]
                if not fcs:
                    break
                results = []
                for fc in fcs:
                    res = execute_playwright_action(
                        fc.name, dict(fc.args) if fc.args else {}, page
                    )
                    results.append((fc.name, res))
                sc, cu = capture_state(page)
                frp = build_function_responses(results, sc, cu)
                submit_contents.append(
                    Content(
                        role="user",
                        parts=[Part(function_response=fr) for fr in frp],
                    )
                )

            final_sc, _ = capture_state(page)
            submission.screenshot_b64 = base64.b64encode(final_sc).decode("utf-8")
            submission.status = FormSubmissionStatus.SUBMITTED
            submission.submitted_at = datetime.utcnow()
        except Exception as e:
            logger.error(f"[FormAgent] Submission error: {e}")
            submission.status = FormSubmissionStatus.FAILED
            submission.error_message = str(e)

        return submission


# CLI entrypoint
if __name__ == "__main__":
    import argparse
    import json
    import sys

    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="LawSync Form Filling Agent")
    parser.add_argument("--form-url", required=True, help="Google Form URL")
    parser.add_argument(
        "--fields", required=True, help='JSON dict of field_label: value'
    )
    parser.add_argument(
        "--confirm", action="store_true", help="Actually submit the form"
    )
    args = parser.parse_args()

    try:
        fields = json.loads(args.fields)
    except json.JSONDecodeError as e:
        print(f"Error: --fields must be valid JSON: {e}")
        sys.exit(1)

    agent = FormFillingAgent()
    result = agent.fill_form(args.form_url, fields, confirm=args.confirm)
    print(f"Status: {result.status.value}")
    print(f"Form URL: {result.form_url}")
    if result.screenshot_b64:
        print(f"Screenshot captured: {len(result.screenshot_b64)} chars (base64 PNG)")
    if result.error_message:
        print(f"Error: {result.error_message}")
    if result.submitted_at:
        print(f"Submitted at: {result.submitted_at}")
