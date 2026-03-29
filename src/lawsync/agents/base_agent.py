"""Base agent loop utilities for Gemini Computer Use actions."""

import time
from typing import Any

from google.genai import types

SCREEN_WIDTH = 1440
SCREEN_HEIGHT = 900


def denormalize_x(x: int) -> int:
    return int(x / 1000 * SCREEN_WIDTH)


def denormalize_y(y: int) -> int:
    return int(y / 1000 * SCREEN_HEIGHT)


def execute_playwright_action(fname: str, args: dict, page) -> dict:
    """Execute a single Gemini Computer Use action via Playwright. Returns result dict."""
    try:
        if fname == "open_web_browser":
            pass
        elif fname == "navigate":
            page.goto(args["url"], timeout=15000)
        elif fname == "click_at":
            page.mouse.click(denormalize_x(args["x"]), denormalize_y(args["y"]))
        elif fname == "hover_at":
            page.mouse.move(denormalize_x(args["x"]), denormalize_y(args["y"]))
        elif fname == "type_text_at":
            x, y = denormalize_x(args["x"]), denormalize_y(args["y"])
            page.mouse.click(x, y)
            if args.get("clear_before_typing", True):
                page.keyboard.press("Meta+A")
                page.keyboard.press("Backspace")
            page.keyboard.type(args["text"])
            if args.get("press_enter", True):
                page.keyboard.press("Enter")
        elif fname == "key_combination":
            page.keyboard.press(args["keys"])
        elif fname == "scroll_document":
            direction = args["direction"]
            if direction == "down":
                page.keyboard.press("PageDown")
            elif direction == "up":
                page.keyboard.press("PageUp")
            elif direction == "left":
                page.keyboard.press("ArrowLeft")
            elif direction == "right":
                page.keyboard.press("ArrowRight")
        elif fname == "scroll_at":
            x, y = denormalize_x(args["x"]), denormalize_y(args["y"])
            magnitude = args.get("magnitude", 800)
            direction = args["direction"]
            delta = int(magnitude / 1000 * 800)
            dx = delta if direction == "right" else (-delta if direction == "left" else 0)
            dy = delta if direction == "down" else (-delta if direction == "up" else 0)
            page.mouse.wheel(dx, dy)
        elif fname == "drag_and_drop":
            page.mouse.move(denormalize_x(args["x"]), denormalize_y(args["y"]))
            page.mouse.down()
            page.mouse.move(
                denormalize_x(args["destination_x"]),
                denormalize_y(args["destination_y"]),
            )
            page.mouse.up()
        elif fname == "go_back":
            page.go_back()
        elif fname == "go_forward":
            page.go_forward()
        elif fname == "wait_5_seconds":
            time.sleep(5)
        elif fname == "search":
            page.goto("https://www.google.com")
        else:
            return {"warning": f"Unimplemented action: {fname}"}

        try:
            page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        time.sleep(0.5)
        return {}
    except Exception as e:
        return {"error": str(e)}


def capture_state(page) -> tuple[bytes, str]:
    """Take screenshot and return (screenshot_bytes, current_url)."""
    screenshot = page.screenshot(type="png")
    return screenshot, page.url


def build_function_responses(
    results: list[tuple[str, dict]], screenshot: bytes, current_url: str
) -> list:
    """Build FunctionResponse parts from executed action results."""
    responses = []
    for name, result in results:
        response_data = {"url": current_url, **result}
        responses.append(
            types.FunctionResponse(
                name=name,
                response=response_data,
                parts=[
                    types.FunctionResponsePart(
                        inline_data=types.FunctionResponseBlob(
                            mime_type="image/png",
                            data=screenshot,
                        )
                    )
                ],
            )
        )
    return responses
