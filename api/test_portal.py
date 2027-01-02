"""Integration suite using an isolated schema on a disposable PostgreSQL database."""

from io import BytesIO
from pathlib import Path
import json
import os
from uuid import uuid4
import unittest
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.main import app, db_session, ORIGIN, COOKIE
from api.schema import Portal

URL = os.getenv("V1_TEST_POSTGRES")
HEADERS = {"Origin": ORIGIN, "X-Portal": "1"}


@unittest.skipUnless(URL, "Supply V1_TEST_POSTGRES for portal integration tests")
class PortalChecks(unittest.TestCase):
    def setUp(self):
        engine = create_engine(URL)
        self.addCleanup(engine.dispose)
        conn = engine.connect()
        self.addCleanup(conn.close)
        txn = conn.begin()
        self.addCleanup(txn.rollback)
        schema = "portal_test_" + uuid4().hex
        conn.exec_driver_sql("CREATE SCHEMA " + schema)
        conn.exec_driver_sql("SET LOCAL search_path TO " + schema)
        Portal.metadata.create_all(conn)
        factory = sessionmaker(bind=conn, join_transaction_mode="create_savepoint")

        def isolated():
            with factory() as db:
                yield db

        app.dependency_overrides[db_session] = isolated
        self.addCleanup(app.dependency_overrides.clear)
        if isinstance(self, PortalChecks):
            mail = patch.dict(os.environ, PORTAL_MAIL="off")
            mail.start()
            self.addCleanup(mail.stop)
        self.user = self.register()

    def register(self):
        client = TestClient(app, headers=HEADERS, base_url=ORIGIN)
        self.addCleanup(client.close)
        self.auth = {
            "email": uuid4().hex + "@example.com",
            "password": "synthetic-only-123",
        }
        result = client.post(
            "/api/register", json=dict(self.auth, business="Test studio")
        )
        self.assertEqual(result.status_code, 201, result.text)
        self.assertIn("HttpOnly", result.headers["set-cookie"])
        return client

    def submit(self, kind="ledger", raw=None, accepted=False, xlsx=False):
        raw = raw or Path("samples/" + kind + ".csv").read_bytes()
        filename = "sample.csv"
        if xlsx:
            file = BytesIO()
            pd.read_csv(BytesIO(raw)).to_excel(file, index=False)
            raw = file.getvalue()
            filename = "sample.xlsx"
        files = {"file": (filename, raw)}
        check = self.user.post("/api/inspect", files=files)
        self.assertEqual(check.status_code, 200, check.text)
        fields = (
            ["Date", "Sales", "Cost", "Product"]
            if kind == "ledger"
            else ["Date", "Description", "Debit", "Credit"]
        )
        return self.user.post(
            "/api/reports",
            files=files,
            data={
                "kind": kind,
                "fields": json.dumps(fields),
                "pattern": "ISO" if kind == "ledger" else "DMY",
                "source": check.json()["digest"],
                "title": "Review",
                "accept_repeats": accepted,
            },
        )

    def test_scope_and_exports(self):
        row = self.submit()
        self.assertEqual(row.status_code, 200, row.text)
        self.assertEqual(row.json()["total"][2], 2650000)
        url = "/api/reports/" + row.json()["id"]
        other = self.register()
        self.assertEqual(other.get("/api/reports").json(), [])
        for suffix in ("", "/download/pdf", "/download/xlsx"):
            self.assertEqual(other.get(url + suffix).status_code, 404)
            self.assertEqual(self.user.get(url + suffix).status_code, 200)
        bank = self.submit("bank", xlsx=True)
        self.assertEqual(bank.json()["total"][2], 3300000)
        body = self.user.get("/api/reports/" + bank.json()["id"]).text
        self.assertNotIn("Client payment", body)

    def test_theme_is_private_and_validated(self):
        path = "/api/me/theme"
        other = self.register()
        palette = {"colors": ["#12AB34", "#004488", "#ff9900"], "angle": 135}

        def save(theme):
            return self.user.patch(path, json={"theme": theme})

        self.assertEqual(save(palette).json()["theme"], palette)
        self.assertIsNone(other.get("/api/me").json()["theme"])
        for change in [
            {"angle": 361},
            {"angle": True},
            {"colors": ["#ffffff"]},
            {"colors": ["#aaaaaa", "url(test)", "#ffffff"]},
            {"owner": "other"},
        ]:
            self.assertEqual(save(palette | change).status_code, 422)
        self.assertEqual(self.user.get("/api/me").json()["theme"], palette)
        self.assertEqual(save(palette | {"angle": 90}).json()["theme"]["angle"], 90)
        self.assertEqual(save(None).status_code, 200)
        self.assertIsNone(self.user.get("/api/me").json()["theme"])

    def test_private_admission(self):
        client = self.user
        payload = dict(self.auth, business="Beta", email="invited@example.com")
        with patch.dict(os.environ, PORTAL_STAGE="private", PORTAL_BETA_EMAILS=""):
            for cap in ["", "0", "3", "2"]:
                os.environ["PORTAL_BETA_CAP"] = cap
                self.assertEqual(
                    client.post("/api/register", json=payload).status_code, 403
                )
            os.environ["PORTAL_BETA_EMAILS"] = " INVITED@example.com "
            self.assertEqual(
                client.post("/api/register", json=payload).status_code, 201
            )
            os.environ["PORTAL_BETA_CAP"] = "0"
            self.assertEqual(client.get("/api/me").json()["email"], payload["email"])

    def test_portal_tools(self):
        from reportlab.pdfgen.canvas import Canvas
        from api import identity

        pdf = BytesIO()
        doc = Canvas(pdf)
        doc.drawString(40, 700, "Expense review")
        doc.save()
        res = self.user.post(
            "/api/pdf/extract", files={"file": ("test.pdf", pdf.getvalue())}
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertIn("Expense review", res.json()["pages"][0]["text"])
        self.assertEqual(
            self.user.post(
                "/api/pdf/extract", files={"file": ("bad.pdf", b"%PDF-bad")}
            ).status_code,
            422,
        )
        files = {
            "file": (
                "ledger.csv",
                b"Date,Product,Region,Sales,Cost,Tax,Other\n2026-01-02,=X,<b>,125,20,5,10\n",
            )
        }
        check = self.user.post("/api/inspect", files=files).json()
        self.assertEqual(len(check["preview"]), 1)
        data = dict(
            kind="ledger",
            title="<demo>",
            fields=json.dumps(["Date", "Sales", "Cost", "Product"]),
            pattern="ISO",
            source=check["digest"],
            options=json.dumps(dict(cost=["Tax"], sales=["Other"], factors=["Region"])),
        )
        saved = self.user.post("/api/reports", files=files, data=data).json()
        self.assertEqual(saved["total"][:3], [13500, 2500, 11000])
        url = "/api/reports/" + saved["id"]
        self.assertEqual(
            self.user.get(url).json()["data"]["factors"]["Region"]["<b>"][2], 11000
        )
        self.assertEqual(
            self.user.post("/api/convert?fmt=pdf", files=files).status_code, 422
        )
        for fmt in ["pdf", "html", "json", "csv", "xlsx"]:
            source = (
                {"file": ("simple.csv", Path("samples/ledger.csv").read_bytes())}
                if fmt == "pdf"
                else files
            )
            converted = self.user.post("/api/convert?fmt=" + fmt, files=source)
            self.assertEqual(converted.status_code, 200)
            self.assertGreater(len(converted.content), 20)
        self.assertEqual(
            self.user.post(
                "/api/convert?fmt=csv&report_id=" + saved["id"], files=files
            ).content[:2],
            b"PK",
        )
        self.assertEqual(self.user.get(url + "/download/pptx").content[:2], b"PK")
        self.assertIn("'=X", self.user.get(url + "/download/csv").text)
        self.assertIn("&lt;demo&gt;", self.user.get(url + "/download/html").text)
        self.assertEqual(self.user.get(url + "/download/json").json()["unit"], "paise")
        self.assertEqual(
            self.user.post(
                "/api/reports",
                files=files,
                data=dict(data, options='{"sales":["Cost"]}'),
            ).status_code,
            422,
        )
        payload = dict(
            subject="Review",
            recipient=self.auth["email"],
            formats=["csv", "pdf"],
            chart=True,
        )
        self.assertEqual(self.user.post(url + "/email", json=payload).status_code, 403)
        with patch.object(identity, "verified", return_value=True), patch.object(
            identity, "mail_enabled", return_value=True
        ), patch.object(identity, "send_message") as send:
            self.assertEqual(
                self.user.post(
                    url + "/email", json=dict(payload, recipient="other@example.com")
                ).status_code,
                403,
            )
            self.assertEqual(
                self.user.post(url + "/email", json=payload).status_code, 200
            )
            self.assertEqual(len(list(send.call_args.args[0].iter_attachments())), 2)
        other = self.register()
        self.assertEqual(
            other.post(
                "/api/convert?fmt=csv&report_id=" + saved["id"], files=files
            ).status_code,
            404,
        )
        self.assertEqual(other.post(url + "/email", json=payload).status_code, 404)
        self.assertEqual(other.get(url + "/download/json").status_code, 404)

    def test_session(self):
        token = self.user.cookies[COOKIE]
        self.assertEqual(
            self.user.patch("/api/me", json={"business": "Second name"}).json()[
                "business"
            ],
            "Second name",
        )
        self.assertEqual(
            self.user.post(
                "/api/logout", headers={"origin": "https://example.invalid"}
            ).status_code,
            403,
        )
        self.user.post("/api/logout")
        self.user.cookies.set(COOKIE, token, path="/api")
        self.assertEqual(self.user.get("/api/me").status_code, 401)
        self.user.cookies.clear()
        self.assertEqual(self.user.post("/api/login", json=self.auth).status_code, 200)
        self.assertEqual(self.user.get("/api/me").json()["business"], "Second name")

    @patch("api.main.QUOTA", 1)
    def test_repeats_and_quota(self):
        raw = Path("samples/ledger.csv").read_bytes()
        repeated = raw + raw.splitlines()[-1] + b"\n"
        self.assertEqual(self.submit(raw=repeated).status_code, 409)
        self.assertEqual(
            self.submit(raw=raw.replace(b"5000,", b"invalid,")).status_code, 422
        )
        first = self.submit()
        self.assertEqual(first.json()["id"], self.submit().json()["id"])
        self.assertEqual(self.submit("bank").status_code, 429)
        self.assertEqual(self.user.get("/api/me").json()["used"], 1)

    def test_invalid_inputs(self):
        result = self.user.post(
            "/api/login", json={"email": "bad", "password": "secret"}
        )
        self.assertEqual(result.status_code, 422)
        self.assertNotIn("secret", result.text)
        sheet = BytesIO()
        pd.DataFrame(
            [["2026-01-01", "Product", "=2+3", 4]],
            columns=["Date", "Product", "Sales", "Cost"],
        ).to_excel(sheet, index=False)
        result = self.user.post(
            "/api/inspect", files={"file": ("data.xlsx", sheet.getvalue())}
        )
        self.assertEqual(result.status_code, 422)
        self.assertEqual(self.user.get("/api/me").json()["used"], 0)

    def test_standalone_reports(self):
        other = self.register()
        def submit(kind, raw, fmt="csv", **options):
            files = {"file": ("single." + fmt, raw)}
            meta = self.user.post("/api/inspect", files=files).json()
            data = dict(kind=kind, source=meta["digest"], pattern="ISO",
                        fields=json.dumps(meta["columns"]), title="Independent")
            return self.user.post("/api/reports", files=files, data={**data, **options})

        raw = b"Date,Amount\n2027-01-01,0\n2027-02-12,100.25\n"
        for kind in ("expense", "sales"):
            view = submit(kind, raw, preview=True).json()
            self.assertEqual(view["total"], [10025])
            self.assertEqual(view["months"]["2027-01"], [0])
            self.assertEqual(view["groups"], {})
            bad = submit(kind, raw.replace(b"100.25", b""))
            self.assertEqual(bad.status_code, 422)
            self.assertEqual(bad.json()["issues"], [[3, "Amount", "amount"]])
            self.assertEqual(submit(kind, raw, fields='["Date","Date"]').status_code, 422)
        self.assertEqual(self.user.get("/api/me").json()["used"], 0)
        for kind, total in (("sales", 2000000), ("expense", 365000)):
            saved = submit(kind, raw).json()
            self.assertEqual(saved["kind"], kind)
            self.assertEqual(submit(kind, raw).json()["id"], saved["id"])
            for fmt in ["csv", "xlsx"]:
                content = self.user.get(f"/api/templates/{kind}/{fmt}").content
                row = submit(kind, content, fmt).json()
                self.assertEqual(row["total"], [total])
                url = "/api/reports/" + row["id"]
                snap = self.user.get(url).json()["data"]
                self.assertEqual(sum(v[0] for v in snap["groups"].values()), total)
                self.assertEqual(other.get(url).status_code, 404)
                insights = self.user.post(url + "/insights", json={"month": "2027-01"})
                self.assertEqual(insights.status_code, 422)
                self.assertIn("complete ledger", insights.json()["detail"])
            for suffix in ["csv", "json", "html", "xlsx", "pdf", "pptx"]:
                res = self.user.get(url + "/download/" + suffix)
                self.assertEqual(res.status_code, 200)
                self.assertTrue(res.content)
                if suffix in ("csv", "html"):
                    self.assertNotIn("Profit", res.text)
                    self.assertNotIn("Margin", res.text)
        self.assertEqual(self.user.get("/api/me").json()["used"], 6)
