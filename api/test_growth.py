"""Acquisition journeys using PostgreSQL savepoints and simulated provider responses."""

import os, unittest, json, hmac, time
from urllib.parse import urlparse, parse_qs
from unittest.mock import patch
from api import test_portal, test_commerce
from api.schema import Refund, Invoice, Report
from sqlalchemy import select


@unittest.skipUnless(test_portal.URL, "Supply V1_TEST_POSTGRES")
class Growth(unittest.TestCase):
    register = test_portal.PortalChecks.register
    submit = test_portal.PortalChecks.submit
    token = test_commerce.Commerce.token
    verify = test_commerce.Commerce.verify

    def setUp(self):
        test_commerce.Commerce.setUp(self)
        os.environ.update(GOOGLE_CLIENT_ID="test.example", GOOGLE_CLIENT_SECRET="test")
        self.admin = self.user
        self.verify(self.admin)
        os.environ["PORTAL_ADMIN_IDS"] = self.admin.get("/api/me").json()["id"]

    def client(self):
        c = test_portal.TestClient(
            test_portal.app, base_url=test_portal.ORIGIN, headers=test_portal.HEADERS
        )
        self.addCleanup(c.close)
        return c

    def oauth(self, c, link=False):
        start = c.post("/api/google/start", json=dict(link=link))
        self.assertEqual(start.status_code, 200, start.text)
        params = parse_qs(urlparse(start.json()["url"]).query)
        self.assertEqual(params["code_challenge_method"], ["S256"])
        return (
            "/api/google/callback?code=test&state=" + params["state"][0],
            params["nonce"][0],
        )

    @patch("api.google_login.exchange")
    def test_google_capacity(self, exchange):
        c = self.client()
        path, nonce = self.oauth(c)
        exchange.return_value = dict(
            email="closed@example.com", sub="capacity", nonce=nonce, email_verified=True
        )
        with patch.dict(os.environ, PORTAL_BETA_CAP="0"):
            self.assertIn(
                "closed", c.get(path, follow_redirects=False).headers["location"]
            )
            self.assertEqual(c.get("/api/me").status_code, 401)

    @patch("api.google_login.exchange")
    def test_google(self, exchange):
        c = self.client()
        path, nonce = self.oauth(c)
        self.assertIn(
            "failed",
            self.client().get(path, follow_redirects=False).headers["location"],
        )
        exchange.assert_not_called()
        exchange.return_value = dict(
            email="new@example.com", sub="google-test", nonce=nonce, email_verified=True
        )
        self.assertTrue(
            c.get(path, follow_redirects=False)
            .headers["location"]
            .endswith("/workspace")
        )
        account = c.get("/api/me").json()
        self.assertTrue(account["verified"])
        self.assertFalse(account["admin"])
        self.assertIn("failed", c.get(path, follow_redirects=False).headers["location"])
        exchange.assert_called_once()
        c.post("/api/logout")
        path, nonce = self.oauth(c)
        exchange.return_value["nonce"] = nonce
        c.get(path, follow_redirects=False)
        self.assertEqual(c.get("/api/me").json()["id"], account["id"])

    @patch("api.google_login.exchange")
    def test_explicit_link(self, exchange):
        c = self.client()
        path, nonce = self.oauth(c)
        exchange.return_value = dict(
            email=self.auth["email"], sub="test", nonce="invalid", email_verified=True
        )
        self.assertIn("failed", c.get(path, follow_redirects=False).headers["location"])
        path, nonce = self.oauth(c)
        exchange.return_value["nonce"] = nonce
        self.assertIn(
            "google=link", c.get(path, follow_redirects=False).headers["location"]
        )
        self.assertEqual(c.get("/api/me").status_code, 401)
        path, nonce = self.oauth(self.admin, True)
        exchange.return_value["nonce"] = nonce
        self.admin.get(path, follow_redirects=False)
        self.assertTrue(self.admin.get("/api/growth").json()["linked"])

    def test_referrals_and_activation(self):
        c = self.register()
        self.assertEqual(c.post("/api/partner/create").status_code, 403)
        self.verify(c)
        self.assertEqual(c.post("/api/partner/create").status_code, 200)
        code = c.get("/api/growth").json()["code"]
        self.user = self.client()
        self.auth = dict(email="new@example.com", password="password-sample")
        self.assertEqual(
            self.user.post(
                "/api/register", json=dict(self.auth, business="New", referral=code)
            ).status_code,
            201,
        )
        self.verify(self.user)
        self.assertTrue(self.user.get("/api/growth").json()["show"])
        self.assertEqual(
            self.user.post(
                "/api/welcome", json=dict(goal="bank", finished=True)
            ).status_code,
            200,
        )
        self.assertFalse(self.user.get("/api/growth").json()["show"])
        self.assertEqual(c.get("/api/me").json()["limit"], 10)
        self.assertEqual(self.submit().status_code, 200)
        self.assertEqual(c.get("/api/me").json()["limit"], 11)
        self.assertEqual(c.get("/api/admin/growth").status_code, 403)
        self.assertEqual(self.admin.get("/api/admin/growth").json()["referred"], 1)

    def notify(self, plan, amount, period):
        stamp = int(time.time())
        obj = dict(
            id="sub_1",
            plan_id=plan,
            status="active",
            current_end=stamp + period * 86400,
        )
        payment = dict(
            id="pay_" + str(period), currency="INR", amount=amount, status="captured"
        )
        body = json.dumps(
            dict(
                event="subscription.charged",
                created_at=stamp + period,
                payload=dict(
                    subscription=dict(entity=obj), payment=dict(entity=payment)
                ),
            )
        ).encode()
        sig = hmac.digest(b"dummy", body, "sha256").hex()
        return self.client().post(
            "/api/razorpay/webhook", content=body, headers={"X-Razorpay-Signature": sig}
        )

    def test_affiliate_upgrade_downgrade(self):
        for code, price, quota in [("ONE", 10000, 30), ("TWO", 20000, 60)]:
            plan = dict(
                code=code,
                name=code,
                amount=price,
                period="monthly",
                quota=quota,
                active=True,
            )
            self.assertEqual(
                self.admin.post("/api/admin/plans", json=plan).status_code, 200
            )
        partner = self.register()
        self.verify(partner)
        partner.post("/api/partner/apply")
        action = "/api/admin/partner/" + partner.get("/api/me").json()["id"]
        decision = dict(status="approved", percent=12)
        self.assertEqual(partner.post(action, json=decision).status_code, 403)
        self.assertEqual(self.admin.post(action, json=decision).status_code, 200)
        c = self.client()
        self.auth = dict(email="buyer@example.com", password="test-password-1234")
        c.post(
            "/api/register",
            json=dict(
                self.auth,
                business="Buyer",
                referral=partner.get("/api/growth").json()["code"],
            ),
        )
        self.verify(c)

        def choice(code):
            return dict(
                plan=code,
                quote=c.post("/api/quote", json=dict(plan=code)).json()["quote"],
            )

        with patch(
            "api.billing.provider",
            side_effect=[
                dict(id="plan_1"),
                dict(id="sub_1", short_url="https://rzp.io/example"),
            ],
        ):
            self.assertEqual(
                c.post("/api/checkout", json=choice("ONE")).status_code, 200
            )
        self.assertEqual(self.notify("plan_1", 10000, 1).status_code, 200)
        for code, plan, period, price, old, new in [
            ("TWO", "plan_2", 2, 20000, 30, 60),
            ("ONE", "plan_3", 3, 10000, 60, 30),
        ]:
            data = choice(code)
            with patch(
                "api.billing.provider",
                side_effect=[
                    dict(id=plan),
                    dict(id="sub_1", has_scheduled_changes=True),
                ],
            ) as gateway:
                self.assertEqual(c.post("/api/change-plan", json=data).status_code, 200)
                self.assertEqual(gateway.call_args.kwargs["method"], "PATCH")
                self.assertEqual(c.post("/api/change-plan", json=data).status_code, 409)
            if period == 2:
                from api.reminders import send_due

                for db in test_portal.app.dependency_overrides[
                    test_portal.db_session
                ]():
                    self.assertEqual(send_due(db), 1)
                self.assertIn("₹200.00", self.mail.call_args.args[0].get_content())
            self.assertEqual(c.get("/api/me").json()["limit"], old)
            self.assertEqual(self.notify(plan, price - 1, period).status_code, 409)
            self.assertEqual(self.notify(plan, price, period).status_code, 200)
            self.assertEqual(c.get("/api/me").json()["limit"], new)
        self.assertTrue(self.notify("plan_1", 10000, 1).json()["duplicate"])
        self.assertEqual(partner.get("/api/growth").json()["commission"], 1200)
        for db in test_portal.app.dependency_overrides[test_portal.db_session]():
            key = db.scalar(select(Invoice.id).where(Invoice.payment == "pay_1"))
            db.add(Refund(invoice=key, status="processed", reason="test"))
            db.commit()
        self.assertEqual(partner.get("/api/growth").json()["commission"], 0)
        metrics = self.admin.get("/api/admin/growth").json()
        self.assertEqual(sum(r["net"] for r in metrics["rows"]), 30000)

    def test_retention_and_launch(self):
        from api.schema import now
        from datetime import timedelta

        self.submit()
        self.submit("bank")
        for db in test_portal.app.dependency_overrides[test_portal.db_session]():
            db.scalar(select(Report).where(Report.kind == "bank")).created = (
                now().replace(day=1) - timedelta(days=1)
            )
            db.commit()
        dashboard = self.admin.get("/api/admin/growth").json()
        self.assertTrue(dashboard["checks"]["live_disabled"])
        self.assertEqual(len(dashboard["rows"]), 12)
        self.assertEqual(dashboard["rows"][0]["retained"], 1)
        with patch.dict(os.environ, GOOGLE_CLIENT_SECRET=""):
            self.assertEqual(
                self.admin.post("/api/google/start", json={}).status_code, 503
            )
