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
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("response", lambda r: print(r.status, r.url) if "/api/" in r.url else None)
    base = "http://localhost:3000"
    response = page.goto(base, wait_until="networkidle")
    policy = response.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in policy and "'nonce-" in policy
    assert response.headers["x-frame-options"] == "DENY"
    assert page.request.get(base).headers["content-security-policy"] != policy
    assert page.locator('link[rel="canonical"]').count() == 1
    assert page.locator('script[type="application/ld+json"]').count() == 1
    assert "noindex" in page.request.get(base + "/workspace").headers["x-robots-tag"]
    page.locator(".periods button").last.click()
    page.get_by_text("₹10,000", exact=True).first.wait_for()
    assert page.locator(".preview strong").inner_text() == "₹10,000"
    page.locator(".periods button").first.click()
    page.get_by_text("₹26,500", exact=True).first.wait_for()
    page.get_by_text("Try live demo", exact=True).click()
    page.get_by_role("button", name="Bank cash flow").click()
    page.get_by_text("₹33,000", exact=True).wait_for()
    page.locator('input[type="range"]').fill("10")
    page.get_by_text("₹35,200", exact=True).wait_for()
    page.get_by_text("Create a workspace", exact=True).click()
    email = uuid4().hex + "@example.com"
    password = uuid4().hex
    page.get_by_label("Business name").fill("Pilot business")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Create account").click()
    page.get_by_text("Pilot business", exact=True).wait_for()
    page.locator(".welcome h3").wait_for()
    assert page.locator(".welcome").evaluate(
        "e => getComputedStyle(e).backgroundImage.includes('gradient')"
    )
    page.get_by_text("Compare sales and costs", exact=True).click()
    page.get_by_text("Finish setup", exact=True).click()
    page.get_by_text("Statement or ledger", exact=True).wait_for()
    page.get_by_role("button", name="Try demo data").click()
    page.get_by_label("Report title").wait_for()
    page.get_by_label("Date format").select_option("DASH")
    page.get_by_role("button", name="Preview without using quota").click()
    page.get_by_role("button", name="Apply suggested format").click()
    page.get_by_role("button", name="Preview without using quota").click()
    page.get_by_text("₹6,000", exact=True).first.wait_for()
    assert page.request.get(base + "/api/me").json()["used"] == 0
    for width in (320, 390, 1380):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.locator("input[type=file]").set_input_files({
            "name": "two.csv", "mimeType": "text/csv",
            "buffer": b"Date,Amount\n2027-01-10,125.50\n2027-02-10,75.50\n"
    })
    for mode, measure in [("Use as expenses", "Expenses"), ("Sales only", "Sales")]:
        page.get_by_role("button", name=mode, exact=True).click()
        page.get_by_label("Report title").wait_for()
        page.get_by_role("button", name="Preview without using quota").click()
        page.get_by_role("heading", name=measure + " · ₹201", exact=True).wait_for()
        page.set_viewport_size({"width": 320, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        page.set_viewport_size({"width": 1380, "height": 940})
    assert page.request.get(base + "/api/me").json()["used"] == 0
    page.get_by_role("button", name="Overview").click()
    page.get_by_role("button", name="Referrals").click()
    page.get_by_text("Verify your email to invite others.", exact=True).wait_for()
    for kind, title, profit in [
        ("ledger", "Profit & loss", "₹26,500"),
        ("bank", "Bank cash flow", "₹33,000"),
    ]:
        page.get_by_role("button", name="New report").click()
        page.get_by_role("button", name=title, exact=True).click()
        page.locator("input[type=file]").set_input_files("samples/" + kind + ".csv")
        page.get_by_label("Report title").fill(title + " example")
        if kind == "ledger":
            page.locator("details.extra summary").click()
            page.locator('input[name="factors"][value="Region"]').check()
            page.locator("details.extra summary").click()
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="Generate report").click()
        page.get_by_text(profit, exact=True).first.wait_for()
        if kind == "ledger":
            page.get_by_role("heading", name="Region", exact=True).wait_for()
        for label in ["PDF", "Excel"]:
            with page.expect_download() as event:
                page.get_by_role("link", name=label, exact=True).click()
            assert event.value.path().stat().st_size > 500
            if label == "PDF":
                report_pdf = event.value.path().read_bytes()
    page.get_by_role("button", name="Generate monthly review").click()
    with page.expect_download() as review:
        page.get_by_role("button", name="Download review").click()
    assert "2026-03" in review.value.path().read_text()
    page.get_by_label("Ask about profit", exact=False).fill("forecast")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".answer").first.get_by_text("forecast", exact=True).wait_for()
    page.get_by_role("button", name="AI Analyser", exact=True).click()
    page.get_by_role("heading", name="Executive summary", exact=True).wait_for()
    with page.expect_download() as analysis:
        page.get_by_role("button", name="Download analysis").click()
    assert "2026-03" in analysis.value.path().read_text()
    page.set_viewport_size({"width": 320, "height": 850})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 1380, "height": 940})
    page.get_by_role("button", name="Ask AI", exact=True).click()
    page.get_by_label("Question for this month").fill("Forecast")
    page.get_by_label("Save this exchange").check()
    page.get_by_role("button", name="Send question", exact=True).click()
    page.locator(".aiAnswer").first.wait_for()
    page.get_by_role("button", name="AI history", exact=True).click()
    page.locator(".aiCentre summary").first.click()
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Delete", exact=True).click()
    page.get_by_text("Choose Save this exchange", exact=False).wait_for()
    page.get_by_role("button", name="Overview", exact=True).click()
    page.locator(".figures").get_by_text("₹33,000", exact=True).wait_for()
    page.get_by_label("Choose report").select_option(index=1)
    page.locator(".figures").get_by_text("₹26,500", exact=True).wait_for()
    page.get_by_label("Reporting period").select_option("2026-03")
    page.locator(".figures").get_by_text("₹10,000", exact=True).wait_for()
    page.get_by_role("button", name="Export & email", exact=True).click()
    for extension in ("CSV", "JSON", "HTML", "PPTX"):
        with page.expect_download() as export:
            page.get_by_role("link", name=extension, exact=True).click()
        assert export.value.path().stat().st_size > 50
    page.get_by_text("Convert a source file", exact=True).click()
    page.get_by_label("Source file", exact=True).set_input_files("samples/ledger.csv")
    page.locator('select[name="format"]').select_option("csv")
    page.get_by_label("Bundle with selected report in a ZIP").check()
    with page.expect_download() as bundle:
        page.get_by_role("button", name="Convert & download").click()
    assert bundle.value.path().read_bytes()[:2] == b"PK"
    page.get_by_role("button", name="PDF extraction", exact=True).click()
    page.get_by_label("Source PDF").set_input_files(
        {
            "name": "review.pdf",
            "mimeType": "application/pdf",
            "buffer": report_pdf,
        }
    )
    page.get_by_role("button", name="Extract PDF", exact=True).click()
    page.get_by_role("button", name="Download text").wait_for()
    page.get_by_role("searchbox").fill("cash flow")
    page.locator("button.list").get_by_text("Bank cash flow example").wait_for()
    assert page.locator("button.list").count() == 1
    page.get_by_role("searchbox").fill("nonexistent")
    page.get_by_text("No matching reports").wait_for()
    page.get_by_role("button", name="Loan planner").click()
    for field, value in [
        ("principal", "10000"),
        ("rate_bps", "12"),
        ("emi", "5100"),
        ("extra", "5000"),
    ]:
        page.locator(f'input[name="{field}"]').fill(value)
    page.get_by_role("button", name="Compare payments").click()
    page.get_by_text("₹50", exact=True).wait_for()
    page.get_by_role("button", name="Subscription").click()
    page.get_by_text("2 of 10 monthly reports", exact=False).wait_for()
    page.get_by_role("button", name="Settings", exact=True).click()
    account = page.request.get(base + "/api/me").json()["id"]
    heading = page.locator("aside .railHeading")
    brand = heading.locator(".brand").bounding_box()
    toggle = heading.get_by_role("button", name="Collapse sidebar")
    box = toggle.bounding_box()
    assert brand["x"] + brand["width"] <= box["x"]
    assert abs(brand["y"] + brand["height"]/2 - box["y"] - box["height"]/2) < 2
    assert box["x"] + box["width"] <= page.locator("aside").bounding_box()["width"] + page.locator("aside").bounding_box()["x"]
    toggle.click()
    assert page.locator(".desk aside").bounding_box()["width"] < 100
    page.reload()
    heading.get_by_role("button", name="Expand sidebar").wait_for()
    page.get_by_role("button", name="Settings", exact=True).click()
    page.get_by_role("link", name="Financial Analyzer", exact=True).click()
    assert page.url == base + "/workspace"
    assert page.get_by_role("button", name="Overview").get_attribute("aria-pressed") == "true"
    assert page.request.get(base + "/api/me").json()["id"] == account
    page.get_by_role("button", name="Expand sidebar").click()
    page.get_by_role("button", name="Settings", exact=True).click()
    preset = page.get_by_role("button", name="Aurora", exact=True)
    preset.focus()
    page.keyboard.press("Enter")
    assert preset.get_attribute("aria-pressed") == "true"
    page.get_by_label("Start colour").fill("#8855aa")
    page.get_by_label("Gradient direction").fill("85")
    page.get_by_role("button", name="Save theme").click()
    page.get_by_text("Theme saved", exact=True).wait_for()
    page.reload()
    page.get_by_role("button", name="Settings", exact=True).click()
    assert page.get_by_label("Start colour").input_value() == "#8855aa"
    assert page.get_by_label("Gradient direction").input_value() == "85"
    page.get_by_role("button", name="Reset to default").click()
    page.get_by_role("button", name="Save theme").click()
    page.get_by_text("Theme saved", exact=True).wait_for()
    assert page.locator(".desk").get_attribute("data-theme") == "default"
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
    page.locator(".mobileMenu").click()
    page.get_by_text("Report history", exact=True).first.click()
    assert page.locator("button.list").count() == 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator(".mobileMenu").click()
    page.get_by_role("link", name="Financial Analyzer", exact=True).click()
    assert page.locator(".mobileMenu").get_attribute("aria-expanded") == "false"
    assert page.request.get(base + "/api/me").json()["id"] == account
    page.locator(".mobileMenu").click()
    page.get_by_role("button", name="Support & trials").click()
    page.get_by_label("Question").fill("Help with a synthetic report")
    page.get_by_role("button", name="Send question").click()
    page.get_by_text("Help with a synthetic report", exact=True).wait_for()
    page.set_viewport_size({"width": 1380, "height": 940})
    page.get_by_role("button", name="AI Analyser", exact=True).click()
    page.get_by_role("button", name="Analyse document", exact=True).click()
    page.get_by_role("button", name="Try demo data").click()
    page.get_by_label("Report title").fill("Comparison demo")
    page.locator('input[name="review"]').check()
    page.get_by_role("button", name="Generate report", exact=True).click()
    page.get_by_label("Baseline report").select_option(index=1)
    page.get_by_text("Δ shows the selected month", exact=False).wait_for()
    with page.expect_download() as comparison:
        page.get_by_role("button", name="Download analysis").click()
    assert "Profit & loss example" in comparison.value.path().read_text()
    page.get_by_role("button", name="Support & trials").click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="हिन्दी").click()
    page.get_by_text("सहायता अनुरोध", exact=True).wait_for()
    page.locator(".mobileMenu").click()
    page.get_by_role("button", name="सदस्यता").click()
    page.get_by_text("चालान", exact=True).wait_for()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto("http://localhost:3000/login")
    page.get_by_text("पासवर्ड भूल गए?").click()
    page.get_by_role("button", name="लिंक भेजें").wait_for()
    page.get_by_role("button", name="English").click()
    page.get_by_text("Send reset link").wait_for()
    page.goto(base + "/policies", wait_until="networkidle")
    assert page.locator("article").count() == 3
    for route in ["/", "/signup", "/login", "/demo", "/access", "/policies"]:
        response = page.goto(base + route, wait_until="networkidle")
        assert response.ok, route
        for language in ["हिन्दी", "English"]:
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), (route, language)
            page.get_by_role("button", name=language, exact=True).click()
            page.get_by_role(
                "button",
                name="English" if language == "हिन्दी" else "हिन्दी",
                exact=True,
            ).wait_for()
    page.goto(base + "/access#invalid/bad")
    page.get_by_role("alert").filter(has_text="Invalid link").wait_for()
    assert not page.locator('input[type="password"]').count()
    for kind, label in [("reset", "New password"), ("verify", "Current password")]:
        page.goto(base + "/login", wait_until="networkidle")
        page.goto(base + "/access#" + kind + "/" + "a" * 43)
        page.get_by_label(label).wait_for()
        assert "#" not in page.url
    if os.getenv("GITHUB_ACTIONS") == "true" or os.getenv("TEST_MAILPIT") == "1":
        from mailpit_journey import verify_recovery

        verify_recovery(page, email, password)
    assert not errors, errors
    client.close()
    print("Portal browser smoke passed")
