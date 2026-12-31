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
