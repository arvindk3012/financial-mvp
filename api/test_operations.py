"""Sandbox customer and administrator flows."""

import unittest, os
from unittest.mock import patch
from datetime import timedelta
from api import billing, test_commerce, test_portal
from api.schema import now


class Safety(unittest.TestCase):
    def test_live_disabled(self):
        with patch.dict(
            os.environ,
            RAZORPAY_MODE="live",
            RAZORPAY_KEY_ID="rzp_live_fake",
            RAZORPAY_KEY_SECRET="fake",
            PORTAL_SELLER="Test",
            RAZORPAY_WEBHOOK_SECRET="fake",
            PORTAL_ORIGIN="https://example.org",
        ):
            self.assertEqual(billing.mode(), "off")


@unittest.skipUnless(test_portal.URL, "Supply V1_TEST_POSTGRES")
class Operations(unittest.TestCase):
    setUp = test_commerce.Commerce.setUp
    register = test_commerce.Commerce.register
    verify = test_commerce.Commerce.verify
    token = test_commerce.Commerce.token

    def test_offer(self):
        a = self.user
        self.verify(a)
        os.environ["PORTAL_ADMIN_IDS"] = a.get("/api/me").json()["id"]
        c = self.register()
        config = dict(days=7, quota=45)
        self.assertEqual(c.post("/api/admin/offer", json=config).status_code, 403)
        self.assertEqual(a.post("/api/admin/offer", json=config).status_code, 200)
        self.assertEqual(c.get("/api/pricing").json()["offer"], config)
        self.assertEqual(c.post("/api/service/trial").status_code, 409)
        self.verify(c)
        self.assertEqual(c.post("/api/service/trial").status_code, 200)
        self.assertEqual(c.post("/api/service/trial").status_code, 409)
        a.post("/api/admin/offer", json=dict(days=0, quota=20))
        self.assertEqual(c.get("/api/me").json()["limit"], 45)
        with patch("api.billing.now", return_value=now() + timedelta(days=8)):
            self.assertEqual(c.get("/api/me").json()["limit"], 10)
        self.assertEqual(c.get("/api/admin/service").status_code, 403)

    def test_tickets(self):
        a = self.user
        self.verify(a)
        os.environ["PORTAL_ADMIN_IDS"] = a.get("/api/me").json()["id"]
        c = self.register()
        self.assertEqual(
            c.post("/api/service/tickets", json=dict(text="Test request")).status_code,
            200,
        )
        self.assertEqual(a.get("/api/service").json()["tickets"], [])
        key = a.get("/api/admin/service").json()["tickets"][0]["id"]
        path = "/api/admin/tickets/" + key
        reply = dict(text="Resolved", closed=True)
        self.assertEqual(c.post(path, json=reply).status_code, 403)
        self.assertEqual(a.post(path, json=reply).status_code, 200)
        self.assertEqual(
            c.get("/api/service").json()["tickets"][0]["reply"], "Resolved"
        )
