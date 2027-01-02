"""Exercise real SMTP delivery inside the disposable Compose stack only."""

import re
import time
from uuid import uuid4


def verify_recovery(page, email, password):
    inbox = "http://127.0.0.1:8025/api/v1"
    base = "http://localhost:3000"

    def follow(kind):
        for _ in range(20):
            messages = page.request.get(inbox + "/messages").json()["messages"]
            for item in messages:
                if not any(to["Address"] == email for to in item["To"]):
                    continue
                body = page.request.get(inbox + "/message/" + item["ID"]).json()["Text"]
                link = re.search(
                    re.escape(base + "/access#" + kind + "/") + r"[\w-]{43}", body
                )
                if link:
                    page.goto(base + "/login", wait_until="networkidle")
                    page.goto(link.group())
                    page.get_by_role("button", name="Confirm", exact=True).wait_for()
                    assert "#" not in page.url
                    return
            time.sleep(0.25)
        raise AssertionError("No matching synthetic " + kind + " email")

    def confirm(value):
        page.locator('input[type="password"]').fill(value)
        page.get_by_role("button", name="Confirm", exact=True).click()
        page.get_by_text("Done. Sign in again.").wait_for()
        assert page.request.get(base + "/api/me").status == 401

    def login(value):
        page.goto(base + "/login")
        page.get_by_label("Email").fill(email)
        page.get_by_label("Password").fill(value)
        page.get_by_role("button", name="Sign in").click()
        page.get_by_text("Updated pilot", exact=True).wait_for()
        assert page.request.get(base + "/api/me").json()["verified"]

    follow("verify")
    confirm(password)
    login(password)
    page.goto(base + "/access")
    page.get_by_label("Email").fill(email)
    page.get_by_role("button", name="Send reset link").click()
    page.get_by_role("status").filter(has_text="If registered").wait_for()
    follow("reset")
    replacement = uuid4().hex
    confirm(replacement)
    login(replacement)
    print("SMTP verification, recovery and session revocation passed")
    page.locator(".mobileMenu").click()
    page.get_by_role("button", name="Export & email", exact=True).click()
    page.get_by_label("Include monthly net chart").check()
    page.get_by_role("button", name="Send report", exact=True).click()
    page.get_by_text("Report submitted to the mail server.").wait_for()
    messages = page.request.get(inbox + "/messages").json()["messages"]
    assert any(
        item["Attachments"] and any(to["Address"] == email for to in item["To"])
        for item in messages
    )
    print("Synthetic report delivery with attachment passed")
