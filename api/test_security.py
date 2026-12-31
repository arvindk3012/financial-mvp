"""Defensive regression checks without external services."""

import os
import subprocess
import sys
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from fastapi import HTTPException
from api import main, billing


class Security(unittest.TestCase):
    def test_rejections_are_private(self):
        with TestClient(main.app) as client:
            headers = {"origin": main.ORIGIN, "x-portal": "1"}
            for extra, status in [
                ({"origin": "https://example.invalid"}, 403),
                ({"sec-fetch-site": "cross-site"}, 403),
                ({"content-encoding": "gzip"}, 415),
                ({"content-length": "65000"}, 413),
            ]:
                response = client.post(
                    "/api/login", headers={**headers, **extra}, json={}
                )
                self.assertEqual(response.status_code, status)
                self.assertIn("no-store", response.headers["cache-control"])
            self.assertEqual(
                client.post("/api/razorpay/webhook/extra", json={}).status_code, 403
            )

    def test_production_guard(self):
        for origin, mode in [
            ("http://example.org", "off"),
            ("https://example.org", "live"),
            ("https://example.org", "off"),
        ]:
            env = dict(
                os.environ,
                PORTAL_ENV="production",
                PORTAL_ORIGIN=origin,
                RAZORPAY_MODE=mode,
                PORTAL_MAIL="off",
            )
            run = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "from api.main import app; assert app.openapi_url is None",
                ],
                env=env,
                capture_output=True,
            )
            if mode == "live" or origin.startswith("http:"):
                self.assertIn(b"RuntimeError: Production", run.stderr)
            else:
                self.assertEqual(run.returncode, 0, run.stderr)

    def test_throttle(self):
        with patch.object(main, "attempts", {}):
            for _ in range(10):
                main.throttle("demo")
            with self.assertRaises(HTTPException) as exc:
                main.throttle("demo")
            self.assertEqual(exc.exception.status_code, 429)
            with patch(
                "api.main.time.monotonic", return_value=main.time.monotonic() + 301
            ):
                main.throttle("demo")
