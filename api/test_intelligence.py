"""Financial arithmetic, privacy, quotas and provider contract."""

import unittest, os, json
from types import SimpleNamespace
from unittest.mock import patch
import httpx
from fastapi import HTTPException
from api import test_portal, test_commerce, intelligence as engine


class Calculations(unittest.TestCase):
    def test_zero_and_amortization(self):
        zero = engine.payoff(
            engine.Loan(principal=10000, emi=1000, extra=1000, rate_bps=0)
        )
        self.assertEqual(
            (zero["base"]["months"], zero["faster"]["months"], zero["saved"]),
            (10, 5, 0),
        )
        result = engine.payoff(
            engine.Loan(principal=10000, emi=5100, extra=5000, rate_bps=1200)
        )
        self.assertEqual(result["base"], dict(months=2, interest=150))
        self.assertEqual(result["saved"], 50)
        with self.assertRaises(HTTPException):
            engine.payoff(engine.Loan(principal=10000, emi=100, extra=0, rate_bps=1200))

    def test_target_and_loss(self):
        result = engine.payoff(
            engine.Loan(principal=10000, rate_bps=0, emi=1000, extra=0, target=3)
        )
        self.assertEqual(result["minimum_extra"], 2334)
        row = SimpleNamespace(
            kind="ledger",
            snapshot=dict(
                months={"2026-03": [100, 120, -20]}, groups={"Demo": [100, 120, -20]}
            ),
        )
        self.assertEqual(engine.insights(row)["losses"], [("Demo", 20)])

    def test_legacy_and_gaps(self):
        months = {"2026-01": [100, 50, 50], "2026-03": [0, 150, -150]}
        row = SimpleNamespace(
            kind="bank", snapshot=dict(months=months, groups={"Food": [0, 200, -200]})
        )
        d = engine.insights(row)
        self.assertEqual(d["breakdown"], [("Food", 200)])
        self.assertIsNone(d["score"])
        self.assertFalse(d["projections"])
        self.assertFalse(d["flags"])

    def test_flag_and_boundary(self):
        months = {f"2026-{k:02}": [200, 100, 100] for k in range(8, 12)}
        months["2026-12"] = [200, 125, 75]
        row = SimpleNamespace(kind="ledger", snapshot=dict(months=months, groups={}))
        d = engine.insights(row)
        self.assertEqual(d["flags"], [dict(month="2026-12", actual=125, baseline=100)])
        self.assertEqual(d["projections"]["2027-03"], 275)
        self.assertFalse(engine.insights(row, "2026-11")["flags"])
        self.assertEqual(engine.expenses.predict("Apollo Pharmacy"), "Healthcare")
        self.assertIsNone(engine.expenses.predict("unknown merchant"))
        self.assertEqual(engine.intents.predict("show forecast"), "trend")


@unittest.skipUnless(test_portal.URL, "Supply V1_TEST_POSTGRES")
class Intelligence(unittest.TestCase):
    register = test_portal.PortalChecks.register
    submit = test_portal.PortalChecks.submit
    verify = test_commerce.Commerce.verify
    token = test_commerce.Commerce.token

    def setUp(self):
        test_commerce.Commerce.setUp(self)
        os.environ["PORTAL_AI"] = "off"
        self.path = "/api/reports/" + self.submit("bank").json()["id"]
        self.body = dict(month="2026-03", balance=10000)

    def admin(self):
        self.verify(self.user)
        os.environ["PORTAL_ADMIN_IDS"] = self.user.get("/api/me").json()["id"]

    def test_owner_and_forecast(self):
        other = self.register()
        for path in ["/insights", "/advisor"]:
            self.assertEqual(
                other.post(self.path + path, json=self.body).status_code, 404
            )
        self.assertEqual(other.get("/api/admin/ai").status_code, 403)
        d = self.user.post(self.path + "/insights", json=self.body).json()
        self.assertEqual(d["projections"]["2026-06"], 3310000)
        self.assertEqual(sum(n for _, n in d["breakdown"]), 2200000)
        self.assertEqual(
            self.user.post(
                self.path + "/advisor", json=dict(self.body, external=True)
            ).status_code,
            403,
        )
        self.assertEqual(
            self.user.post(
                self.path + "/advisor", json=dict(self.body, month="2025-12")
            ).status_code,
            404,
        )
        self.assertEqual(self.user.get("/api/me").json()["used"], 1)

    def test_plan_limits(self):
        self.admin()
        self.assertEqual(
            self.user.post("/api/admin/ai/pilot", json=dict(allowance=1)).status_code,
            200,
        )
        path = self.path + "/advisor"
        result = self.user.post(path, json=dict(self.body, language="hi")).json()
        self.assertIn("नकदी", result["text"])
        self.assertEqual(self.user.post(path, json=self.body).status_code, 429)
        with patch("api.billing.current", return_value={"code": "PRO", "quota": 40}):
            status = self.user.post(path, json=self.body).json()["usage"]
            self.assertEqual(
                (status["tier"], status["used"], status["limit"]), ("plan:PRO", 2, 30)
            )
        self.assertEqual(self.user.get("/api/me").json()["used"], 1)

    def test_provider_and_failure(self):
        os.environ.update(
            PORTAL_AI="openai",
            PORTAL_AI_KEY="synthetic",
            PORTAL_AI_MODEL="example",
            PORTAL_AI_INPUT_USD_PER_M="1.5",
            PORTAL_AI_OUTPUT_USD_PER_M="3",
        )
        body = dict(self.body, question="Show savings", external=True)
        with patch("api.advisor.httpx.post") as post:
            self.assertEqual(
                self.user.post(self.path + "/advisor", json=body).status_code, 403
            )
            post.assert_not_called()
            self.admin()
            post.return_value.json.return_value = dict(
                usage=dict(prompt_tokens=100, completion_tokens=10),
                choices=[dict(message=dict(content="Example"))],
            )
            result = self.user.post(self.path + "/advisor", json=body).json()
            self.assertEqual(result["text"], "Example")
            payload = post.call_args.kwargs["json"]
            self.assertFalse(payload["store"])
            for excluded in (
                self.auth["email"],
                "Test studio",
                "Client payment",
                "Housing",
                "Test merchant",
                self.path,
            ):
                self.assertNotIn(excluded, json.dumps(payload))
            post.side_effect = httpx.TimeoutException("timeout")
            self.assertEqual(
                self.user.post(self.path + "/advisor", json=body).json()["status"],
                "fallback",
            )
        stats = self.user.get("/api/admin/ai").json()
        self.assertEqual(sum(r["micro_usd"] for r in stats["rows"]), 180)
        self.assertNotIn("Show savings", json.dumps(stats))
