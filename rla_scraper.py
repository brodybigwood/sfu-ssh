#!/usr/bin/env python3
"""Scrape available machines from SFU Guacamole portal."""

import json
import subprocess
import sys
import os
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).parent
load_dotenv(SCRIPT_DIR / ".env")

SFU_EMAIL = os.environ["SFU_EMAIL"]
SFU_ID = os.environ["SFU_ID"]
password = os.environ["SFU_PASSWORD"]

GUAC_URL = "https://gateway.its.sfu.ca/guacamole"

def fail(msg):
    print(json.dumps({"error": msg}), file=sys.stderr)
    sys.exit(1)

def try_fill(page, selectors, value, label):
    """Try multiple selectors for a field."""
    for sel in selectors:
        try:
            el = page.wait_for_selector(sel, timeout=5000)
            if el:
                el.fill(value)
                return True
        except Exception:
            continue
    return False

def try_click(page, selectors, label):
    """Try multiple selectors for a button."""
    for sel in selectors:
        try:
            el = page.wait_for_selector(sel, timeout=5000)
            if el:
                el.click()
                return True
        except Exception:
            continue
    return False

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=False,
        args=["--headless=new"]
    )
    context = browser.new_context(
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
    )
    page = context.new_page()

    page.goto(GUAC_URL, wait_until="networkidle")

    # === Step 1: SFU CAS login ===
    if "cas.sfu.ca" in page.url:
        if not try_fill(page, ["#username", 'input[name="username"]'], SFU_ID, "username"):
            fail("CAS username field not found")

        if not try_fill(page, ["#password", 'input[name="password"]'], password, "password"):
            fail("CAS password field not found")

        if not try_click(page, ['input[name="submit"]', 'input[type="submit"]', '#submit'], "submit"):
            fail("CAS submit button not found")

        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass

    # === Step 2: SFU CAS MFA (iframe from mfa.sfu.ca) ===
    if "cas.sfu.ca" in page.url and ("MFA" in page.title() or "Multi-Factor" in page.title()):
        try:
            page.wait_for_selector('iframe[src*="mfa.sfu.ca"]', timeout=15000)
        except Exception:
            pass
        # Find the MFA iframe
        mfa_frame = None
        for frame in page.frames:
            if "mfa.sfu.ca" in frame.url:
                mfa_frame = frame
                break

        if mfa_frame:
            otp = subprocess.run(
                ["python3", str(SCRIPT_DIR / "generate.py")],
                capture_output=True, text=True
            ).stdout.strip()
            try:
                code_input = mfa_frame.wait_for_selector("#code", timeout=10000)
                code_input.fill(otp)
                submit_btn = mfa_frame.wait_for_selector("button:has-text('Submit')", timeout=5000)
                submit_btn.click()
            except Exception as e:
                fail(f"MFA in iframe failed: {e}")
        else:
            if "login.microsoftonline.com" in page.url:
                try_fill(page, ['input[type="email"]'], SFU_EMAIL, "MS email")
                try_click(page, ['input[type="submit"]'], "MS submit")
                try_fill(page, ['input[type="password"]'], password, "MS password")
                try_click(page, ['input[type="submit"]'], "MS submit")

    # === Step 3: Wait for Guacamole ===
    try:
        page.wait_for_url("https://gateway.its.sfu.ca/guacamole**", timeout=30000)
    except Exception:
        pass
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    if "guacamole" not in page.url.lower():
        fail("Did not reach Guacamole page")

    # === Step 4: Expand "Virtual Labs - ENSC", then "Remote Lab A" ===
    page.locator('.caption:has(span.name:text-is("Virtual Labs - ENSC")) .icon.expand').click(timeout=5000)

    page.locator('.caption:has(span.name:text-is("Remote Lab A")) .icon.expand').click(timeout=5000)

    # === Step 5: Extract machines ===
    machines = []
    leaves = page.locator('.connection.empty .name, .connection:not(.expandable) .name')
    count = leaves.count()
    for i in range(count):
        try:
            name = leaves.nth(i).inner_text().strip()
            if name:
                machines.append(name)
        except Exception:
            pass

    browser.close()

    if not machines:
        fail("No machines found (maybe auth failed or page structure changed)")

    for m in sorted(set(machines)):
        print(m.replace("ensc-", "fas-", 1))
