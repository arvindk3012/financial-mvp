"""Synthetic SMTP and gateway integration tests using isolated PostgreSQL schemas."""

import hmac, json, os, time, unittest
from datetime import timedelta
from unittest.mock import patch
from api import test_portal
from api.schema import now


@unittest.skipUnless(test_portal.URL, "Supply V1_TEST_POSTGRES")
class Commerce(unittest.TestCase):
    register = test_portal.PortalChecks.register

    def setUp(self):
        env = patch.dict(
            os.environ,
            PORTAL_MAIL="smtp",
            PORTAL_SELLER="Demo",
            RAZORPAY_MODE="test",
            RAZORPAY_KEY_ID="rzp_test_dummy",
            RAZORPAY_KEY_SECRET="dummy",
            RAZORPAY_WEBHOOK_SECRET="dummy",
            PORTAL_ADMIN_IDS="",
        )
        env.start()
        self.addCleanup(env.stop)
        mail = patch("api.identity.send_message")
        self.mail = mail.start()
        self.addCleanup(mail.stop)
        test_portal.PortalChecks.setUp(self)

    def token(self):
        return (
            self.mail.call_args.args[0]
            .get_content()
            .split("#")[1]
            .split("/")[1]
            .split()[0]
        )

    def verify(self, c):
        data = dict(token=self.token(), password=self.auth["password"])
        self.assertEqual(c.post("/api/access/verify", json=data).status_code, 200)
        self.assertEqual(c.post("/api/access/verify", json=data).status_code, 400)
        self.assertEqual(c.get("/api/me").status_code, 401)
        self.assertEqual(c.post("/api/login", json=self.auth).status_code, 200)

    def test_guided_reporting(self):
        c = self.user
        self.verify(c)
        uid = c.get("/api/me").json()["id"]
        self.assertEqual(c.get("/api/admin/imports").status_code, 403)
        os.environ["PORTAL_ADMIN_IDS"] = uid
        guest = self.register()
        target = guest.get("/api/me").json()["id"]
        role = dict(target=target, grant=True)
        url = "/api/admin/grants"
        self.assertEqual(c.post(url, json=role).status_code, 422)
        self.verify(guest)
        self.assertEqual(c.post(url, json=role).status_code, 200)
        self.assertTrue(guest.get("/api/me").json()["admin"])
        self.assertEqual(guest.post(url, json=dict(role, grant=False)).status_code, 403)
        self.assertEqual(c.post(url, json=dict(role, grant=False)).status_code, 200)
        self.assertEqual(guest.get("/api/admin/imports").status_code, 403)
        names = ["Invoice Date", "Turnover", "Expense", "Item"]
        guide = dict(kind="ledger", headers=names, en="Check amounts", hi="जाँचें")
        self.assertEqual(
            c.post(
                "/api/admin/guides", json=dict(guide, headers=["=1"] + names[1:])
            ).status_code,
            422,
        )
        self.assertEqual(c.post("/api/admin/guides", json=guide).status_code, 200)
        self.assertEqual(guest.get("/api/guides").json()["ledger"]["headers"], names)
        for kind, focus in [
            ("ledger", "sales"),
            ("ledger", "expense"),
            ("bank", "cash"),
        ]:
            for fmt in ["csv", "xlsx"]:
                sample = guest.get(f"/api/templates/{kind}/{fmt}")
                files = {"file": ("demo." + fmt, sample.content)}
                check = guest.post("/api/inspect", files=files).json()
                data = dict(
                    fields=json.dumps(check["columns"]),
                    pattern="DASH",
                    title="Demo",
                    source=check["digest"],
                    kind=kind,
                    preview="true",
                    focus=focus,
                )
                result = guest.post("/api/reports", data=data, files=files)
                self.assertEqual(result.json()["issues"][0][0], 2)
                self.assertEqual(len(result.json()["formats"]), 1)
                data["pattern"] = result.json()["formats"][0]
                view = guest.post("/api/reports", data=data, files=files)
                self.assertEqual(
                    view.json()["total"][2], 600000 if kind == "ledger" else 900000
                )
        self.assertEqual(guest.get("/api/me").json()["used"], 0)
        self.assertEqual(guest.get("/api/reports").json(), [])
        saved = guest.post(
            "/api/reports", data=dict(data, preview="false"), files=files
        ).json()
        self.assertEqual(
            guest.get("/api/reports/" + saved["id"]).json()["data"]["focus"], "cash"
        )
        panel = c.get("/api/admin/imports").json()
        self.assertEqual(panel["counts"]["date"], 6)
        self.assertEqual(len(panel["audit"]), 3)

    def test_expired_link(self):
        from api import identity

        with patch.object(identity, "now", return_value=now() + timedelta(minutes=21)):
            result = self.user.post(
                "/api/access/verify",
                json=dict(token=self.token(), password=self.auth["password"]),
            )
            self.assertEqual(result.status_code, 400)
        self.assertFalse(self.user.get("/api/me").json()["verified"])

    def test_reset(self):
        c = self.user
        self.verify(c)
        unknown = c.post("/api/forgot", json=dict(email="unknown@example.com"))
        result = c.post(
            "/api/forgot",
            json=dict(email=self.auth["email"]),
            headers={"x-language": "hi"},
        )
        self.assertEqual(result.json(), unknown.json())
        self.assertIn("पासवर्ड", self.mail.call_args.args[0]["Subject"])
        data = dict(token=self.token(), password="a-new-password-123")
        self.assertEqual(c.post("/api/access/reset", json=data).status_code, 200)
        self.assertEqual(c.post("/api/access/reset", json=data).status_code, 400)
        self.assertEqual(c.get("/api/me").status_code, 401)
        self.assertEqual(c.post("/api/login", json=self.auth).status_code, 401)
        self.assertEqual(
            c.post(
                "/api/login", json=dict(self.auth, password=data["password"])
            ).status_code,
            200,
        )

    def test_billing(self):
        a = self.user
        os.environ["PORTAL_ADMIN_IDS"] = a.get("/api/me").json()["id"]
        self.assertEqual(a.get("/api/admin").status_code, 403)
        self.verify(a)
        plan = dict(
            code="PRO",
            name="Studio",
            amount=10000,
            period="monthly",
            quota=40,
            active=True,
        )
        self.assertEqual(a.post("/api/admin/plans", json=plan).status_code, 200)
        coupon = dict(
            code="SALE",
            plan="PRO",
            percent=20,
            active=True,
            expires=(now() + timedelta(days=2)).isoformat(),
        )
        self.assertEqual(a.post("/api/admin/coupons", json=coupon).status_code, 200)
        c = self.register()
        choice = dict(plan="PRO", coupon="sale")
        self.assertEqual(c.post("/api/checkout", json=choice).status_code, 403)
        uid = c.get("/api/me").json()["id"]
        self.verify(c)
        self.assertEqual(c.post("/api/admin/plans", json=plan).status_code, 403)
        self.assertEqual(c.post("/api/checkout", json=choice).status_code, 409)
        self.assertEqual(
            c.post("/api/quote", json=dict(plan="PRO", coupon="wrong")).status_code, 400
        )
        q = c.post("/api/quote", json=choice).json()
        self.assertEqual(q["amount"], 8000)
        with patch(
            "api.billing.provider",
            side_effect=[
                {"id": "plan_1"},
                {"id": "sub_1", "short_url": "https://rzp.io/test"},
            ],
        ) as provider:
            row = c.post("/api/checkout", json=dict(choice, quote=q["quote"])).json()
            self.assertEqual(provider.call_args_list[0].args[1]["item"]["amount"], 8000)
            self.assertEqual(
                c.post(
                    "/api/checkout", json=dict(choice, quote=q["quote"])
                ).status_code,
                409,
            )
        a.post("/api/admin/plans", json=dict(plan, quota=80))
        self.assertEqual(c.get("/api/me").json()["limit"], 10)
        stamp = int(time.time())
        sub = dict(
            id="sub_1", plan_id="plan_1", status="active", current_end=stamp + 86400
        )
        payment = dict(id="pay_1", currency="INR", amount=999, status="captured")

        def notify(valid=True):
            body = json.dumps(
                dict(
                    event="subscription.charged",
                    created_at=stamp,
                    payload=dict(
                        subscription=dict(entity=sub), payment=dict(entity=payment)
                    ),
                )
            ).encode()
            signature = hmac.digest(b"dummy", body, "sha256").hex() if valid else "bad"
            return test_portal.TestClient(test_portal.app).post(
                "/api/razorpay/webhook",
                content=body,
                headers={"X-Razorpay-Signature": signature},
            )

        self.assertEqual(notify(False).status_code, 403)
        self.assertEqual(notify().status_code, 409)
        os.environ.update(
            GST_SELLER_ID="27ABCDE1234F1Z5",
            GST_ADDRESS="Demo address",
            GST_SAC="123456",
            GST_RATE_BPS="1800",
        )
        self.assertEqual(
            c.post(
                "/api/service/profile",
                json=dict(name="Sample", address="Test address", state="27"),
            ).status_code,
            200,
        )
        payment["amount"] = 8000
        self.assertEqual(notify().status_code, 200)
        self.assertTrue(notify().json()["duplicate"])
        self.assertEqual(c.get("/api/me").json()["limit"], 40)
        with patch.dict(os.environ, RAZORPAY_MODE="off"):
            self.assertEqual(c.get("/api/me").json()["limit"], 10)
        items = c.get("/api/billing").json()["invoices"]
        self.assertEqual(len(items), 1)
        path = "/api/invoices/" + items[0]["id"]
        self.assertEqual(a.get(path).status_code, 404)
        self.assertTrue(c.get(path).content.startswith(b"%PDF"))
        from io import BytesIO
        from pypdf import PdfReader
        from api.reminders import send_due
        from api.main import db_session

        pdf = PdfReader(BytesIO(c.get(path).content))
        self.assertIn("GST worksheet", pdf.pages[1].extract_text())
        factory = test_portal.app.dependency_overrides[db_session]
        for session in factory():
            self.assertEqual(send_due(session), 1)
            self.assertEqual(send_due(session), 0)
        key = items[0]["id"]
        request = "/api/service/refunds/" + key
        reason = dict(text="Incorrect plan")
        self.assertEqual(a.post(request, json=reason).status_code, 404)
        self.assertEqual(c.post(request, json=reason).status_code, 200)
        self.assertEqual(c.post(request, json=reason).status_code, 409)
        review = "/api/admin/refunds/" + key
        response = dict(
            id="rfnd_1",
            payment_id="pay_1",
            currency="INR",
            amount=8000,
            status="pending",
        )
        with patch("api.billing.provider", return_value=response) as provider:
            self.assertEqual(c.post(review + "/approve").status_code, 403)
            self.assertEqual(a.post(review + "/approve").status_code, 200)
            self.assertEqual(a.post(review + "/approve").status_code, 409)
            provider.assert_called_once()
            response["status"] = "processed"
            self.assertEqual(a.post(review + "/refresh").status_code, 200)
        self.assertEqual(a.get("/api/admin/service").json()["net"], 0)
        self.assertEqual(
            c.get("/api/service").json()["payments"][0]["status"], "processed"
        )
        block = "/api/admin/customers/" + uid + "/block"
        self.assertEqual(a.post(block).status_code, 409)
        with patch(
            "api.billing.provider", return_value=dict(id="sub_1", status="cancelled")
        ):
            self.assertEqual(c.post("/api/cancel/" + row["id"]).status_code, 200)
        self.assertEqual(c.get("/api/me").json()["limit"], 40)
        self.assertEqual(a.post(block).status_code, 200)
        self.assertEqual(c.get("/api/me").status_code, 401)
        self.assertEqual(c.post("/api/login", json=self.auth).status_code, 401)
        self.assertEqual(a.post(block.replace("/block", "/restore")).status_code, 200)
        self.assertEqual(c.post("/api/login", json=self.auth).status_code, 200)
