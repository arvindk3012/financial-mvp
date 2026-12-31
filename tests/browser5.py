"""Optional interactive smoke test. Run only against a disposable local database."""

from playwright.sync_api import sync_playwright
from uuid import uuid4
import os

with sync_playwright() as browser:
    if os.getenv("PORTAL_BROWSER_TEST") != "1":
        raise SystemExit(
            "Set PORTAL_BROWSER_TEST=1 only with a disposable test instance."
        )
    client = browser.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    page = client.new_page(viewport={"width": 1380, "height": 940})
    page.set_default_timeout(12000)
    page.on("pageerror", lambda err: print("Browser error", err))
    page.on("response", lambda r: print(r.status, r.url) if "/api/" in r.url else None)
    page.goto("http://localhost:3000", wait_until="networkidle")
    page.get_by_text("Create a workspace", exact=True).click()
    email = uuid4().hex + "@example.com"
    password = uuid4().hex
    page.get_by_label("Business name").fill("Pilot business")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Create account").click()
    page.get_by_text("Pilot business", exact=True).wait_for()
    for kind, title, profit in [
        ("ledger", "Profit & loss", "₹26,500"),
        ("bank", "Bank cash flow", "₹33,000"),
    ]:
        page.get_by_role("button", name="New report").click()
        page.get_by_role("button", name=title, exact=True).click()
        page.locator("input[type=file]").set_input_files("samples/" + kind + ".csv")
        page.get_by_label("Report title").fill(title + " example")
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="Generate report").click()
        page.get_by_text(profit, exact=True).first.wait_for()
        for label in ["PDF", "Excel"]:
            with page.expect_download() as event:
                page.get_by_role("link", name=label, exact=True).click()
            assert event.value.path().stat().st_size > 500
    page.get_by_role("button", name="Subscription").click()
    page.get_by_text("2 of 10 monthly reports", exact=False).wait_for()
    page.get_by_role("button", name="Settings", exact=True).click()
    page.get_by_label("Business name").fill("Updated pilot")
    page.get_by_role("button", name="Save changes").click()
    page.get_by_text("Updated pilot", exact=True).wait_for()
    page.get_by_role("button", name="Sign out").click()
    page.get_by_role("link", name="Sign in").click()
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.get_by_text("Updated pilot", exact=True).wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_text("Report history", exact=True).first.click()
    assert page.locator("button.list").count() == 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="Support & trials").click()
    page.get_by_label("Question").fill("Help with a synthetic report")
    page.get_by_role("button", name="Send question").click()
    page.get_by_text("Help with a synthetic report", exact=True).wait_for()
    page.get_by_role("button", name="हिन्दी").click()
    page.get_by_text("सहायता अनुरोध", exact=True).wait_for()
    page.get_by_role("button", name="सदस्यता").click()
    page.get_by_text("चालान", exact=True).wait_for()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto("http://localhost:3000/login")
    page.get_by_text("पासवर्ड भूल गए?").click()
    page.get_by_role("button", name="लिंक भेजें").wait_for()
    page.get_by_role("button", name="English").click()
    page.get_by_text("Send reset link").wait_for()
    client.close()
    print("Portal browser smoke passed")
