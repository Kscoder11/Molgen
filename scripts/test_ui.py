"""Read-only local browser acceptance, using an existing Chromium installation."""

import os

from playwright.sync_api import expect, sync_playwright

url = os.getenv("MOLGEN_WEB_URL", "http://127.0.0.1:3000")
with sync_playwright() as p:
    browser = p.chromium.launch(
        channel=os.getenv("MOLGEN_BROWSER", "chrome"),
        headless=True,
        args=["--enable-unsafe-swiftshader"],
    )
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(url)
    expect(page.get_by_text("Connected", exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_role("heading", name="Workspace overview")).to_be_visible()
    page.wait_for_selector(".canvas canvas", timeout=45000)
    for label in [
        "Research Projects",
        "MolGen Forge",
        "DockForge",
        "RankForge",
        "PolicyForge",
        "OptiForge",
        "MDForge",
        "NetForge",
        "DOE Forge",
        "Formulation Forge",
        "Settings",
    ]:
        page.locator("aside").get_by_role("link", name=label, exact=True).click()
        expect(page.get_by_role("heading", name=label, level=1)).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="Toggle navigation").click()
    page.locator("aside").get_by_role("link", name="Overview", exact=True).click()
    expect(page.get_by_role("heading", name="Workspace overview")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert not errors, errors
    print("12 destinations, live API, molecular canvas and mobile navigation passed.")
    browser.close()
