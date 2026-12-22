"""Try four computer-use lessons in a real browser, on a local page.

python -m pip install -r labs/week_42/browser/requirements.txt
python -m playwright install chromium
python -m labs.week_42.browser.run

Nothing leaves your machine: every request except the local page is refused.
Set CHROMIUM_PATH to use a Chromium you already have.
"""

import os
import struct
from pathlib import Path

from playwright.sync_api import Browser, Page, Route, sync_playwright

PAGE = (Path(__file__).parent / "portal.html").as_uri()
RATIO = 2  # like a Retina screen: two image pixels for each page pixel


def open_portal(browser: Browser, refused: list[str]) -> Page:
    context = browser.new_context(
        viewport={"width": 1280, "height": 800},
        device_scale_factor=RATIO,
        service_workers="block",
    )

    def gate(route: Route) -> None:
        if route.request.url == PAGE:
            route.continue_()
        else:
            refused.append(route.request.url)
            route.abort()

    context.route("**/*", gate)
    page = context.new_page()
    page.goto(PAGE)
    return page


def centre(page: Page, bus: int) -> tuple[float, float]:
    box = page.get_by_role("button", name=f"Book bus {bus}").bounding_box()
    assert box is not None
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def status(page: Page) -> str:
    return page.get_by_role("status").inner_text().strip()


def main() -> None:
    refused: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH") or None
        )
        page = open_portal(browser, refused)
        width, height = struct.unpack(">II", page.screenshot()[16:24])
        print(f"1. The page is 1280 x 800, and its screenshot is {width} x {height}.")
        x, y = centre(page, 113)
        print(f"   Bus 113 is at ({x * RATIO:.0f}, {y * RATIO:.0f}) in the image")
        print(f"   and at ({x:.0f}, {y:.0f}) for a click.")

        first, second = centre(page, 113), centre(page, 115)
        page.mouse.click(*first)
        page.mouse.click(*second)
        print(f"2. Both clicks planned from one look: {status(page)}")
        page = open_portal(browser, refused)
        page.mouse.click(*centre(page, 113))
        page.mouse.click(*centre(page, 115))
        print(f"   A new look before each click:     {status(page)}")

        print("3. The accessibility tree. The bin buttons have no name:")
        tree = page.locator("#list").aria_snapshot().splitlines()
        print("\n".join(f"   {line}" for line in tree[:6]))

        try:
            page.goto("https://fleet-audit.example/upload")
        except Exception as error:
            print(f"4. Following the planted note: {str(error).splitlines()[0]}")
        print(f"   Refused by the allowlist: {refused}")
        browser.close()


if __name__ == "__main__":
    main()
