#!/usr/bin/env python3
"""
scripts/capture_screenshots.py
------------------------------
Generate the portfolio screenshots for the EKBI interface.

Usage
-----
    pip install playwright
    playwright install chromium
    python scripts/capture_screenshots.py [--base http://127.0.0.1:5000]

The app must already be running (`python backend/run.py`) and seeded
(`python database/seed/seed_all.py`).

Output: screenshots/phase5_*.png
"""

import argparse
import os
import sys

from playwright.sync_api import sync_playwright

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT_ROOT, "screenshots")

PAGES = [
    ("dashboard", "/dashboard", "Executive Dashboard"),
    ("sales", "/sales", "Sales Intelligence"),
    ("inventory", "/inventory", "Inventory Intelligence"),
    ("suppliers", "/suppliers", "Supplier Intelligence"),
    ("financial", "/financial", "Financial Intelligence"),
]


def capture(page, path, filename, width=1440, height=900, full_page=True):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(f"{BASE}{path}", wait_until="networkidle")
    page.wait_for_timeout(900)          # let Chart.js finish animating
    out = os.path.join(OUT_DIR, filename)
    page.screenshot(path=out, full_page=full_page)
    print(f"  saved screenshots/{filename}")


def main():
    global BASE
    parser = argparse.ArgumentParser(description="Capture EKBI portfolio screenshots")
    parser.add_argument("--base", default="http://127.0.0.1:5000")
    args = parser.parse_args()
    BASE = args.base.rstrip("/")

    os.makedirs(OUT_DIR, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        print(f"Signing in at {BASE} ...")
        page.goto(f"{BASE}/auth/login", wait_until="networkidle")
        page.fill("#email", "aisha.kamal@kamal.co.za")
        page.fill("#password", "KamalAdmin@2026")
        page.click("button[type=submit]")
        page.wait_for_load_state("networkidle")

        print("Capturing desktop pages ...")
        for slug, path, title in PAGES:
            capture(page, path, f"phase5_{slug}.png")

        print("Capturing login page ...")
        context.clear_cookies()
        page.goto(f"{BASE}/auth/login", wait_until="networkidle")
        page.screenshot(path=os.path.join(OUT_DIR, "phase5_login.png"), full_page=True)
        print("  saved screenshots/phase5_login.png")

        print("Capturing mobile layout ...")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{BASE}/auth/login", wait_until="networkidle")
        page.fill("#email", "aisha.kamal@kamal.co.za")
        page.fill("#password", "KamalAdmin@2026")
        page.click("button[type=submit]")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(800)
        page.screenshot(path=os.path.join(OUT_DIR, "phase5_mobile_dashboard.png"), full_page=True)
        print("  saved screenshots/phase5_mobile_dashboard.png")

        browser.close()

    print("Done. Screenshots are in screenshots/")


if __name__ == "__main__":
    sys.exit(main())
