"""Owner-only report delivery, portable exports and transient PDF extraction."""

import csv
import json
import os
import subprocess
import sys
from decimal import Decimal
from email.message import EmailMessage
from html import escape
from io import StringIO
from typing import Literal

from fastapi import Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field, EmailStr
from api import identity
from api.analysis import SINGLE, LIMIT, export_data, analyze
from services.inr_report import paise

MIME = {
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
    "json": "application/json",
    "html": "text/html",
}


def extended(frame, fields, pattern, options):
    if not isinstance(options, dict) or set(options) - {"sales", "cost", "factors"}:
        raise HTTPException(422, "Check analysis fields.")
    keys = [options.get(k, []) for k in ("sales", "cost", "factors")]
    if (
        not isinstance(fields, list)
        or len(fields) != 4
        or any(not isinstance(x, list) or len(x) > 8 for x in keys)
    ):
        raise HTTPException(422, "Check analysis fields.")
    extra = sum(keys, [])
    if not all(isinstance(c, str) and c in frame for c in fields + extra) or len(
        set(fields + extra)
    ) != len(fields + extra):
        raise HTTPException(
            422, "Use separate columns for each amount, date and factor."
        )
    work = frame.copy()
    for column, additions in zip(fields[1:3], keys[:2]):
        if additions:
            try:
                work[column] = [
                    str(Decimal(sum(map(paise, row))) / 100)
                    for row in frame[[column] + additions].itertuples(
                        index=False, name=None
                    )
                ]
            except (ValueError, ArithmeticError):
                raise HTTPException(422, "Check each selected INR amount.") from None
    data = analyze(work, "ledger", fields, pattern)
    data["factors"] = {
        c: analyze(work, "ledger", fields[:3] + [c], pattern)["groups"] for c in keys[2]
    }
    data["mapping"] = {"primary": fields, **options}
    return data


def safe_cell(text):
    return (
        "'" + text
        if text.lstrip().startswith(("=", "+", "-", "@"))
        or text.startswith(("\t", "\r", "\n"))
        else text
    )


def render(row, fmt):
    if fmt in ("xlsx", "pdf"):
        return export_data(row, fmt)
    name_single = SINGLE.get(row.kind)
    idx = 0 if name_single else 2
    data = row.snapshot
    if fmt == "pptx":
        from services.export_service import ExportService

        names = (
            [name_single]
            if name_single
            else (
                ("Sales", "Cost", "Profit")
                if row.kind == "ledger"
                else ("Inflow", "Outflow", "Net")
            )
        )
        summary = {
            "report": row.title,
            **{
                name + " (INR)": f"{Decimal(v)/100:.2f}"
                for name, v in zip(names, data["total"])
            },
        }
        return ExportService().export_data(
            {
                "summary": summary,
                "insights": [
                    f"{m} · {name_single or 'Net'} INR {Decimal(v[idx])/100:.2f}"
                    for m, v in sorted(data["months"].items())
                ],
            },
            "pptx",
            "Report",
        )
    if fmt == "json":
        return json.dumps(
            dict(title=row.title, kind=row.kind, unit="paise", data=data),
            ensure_ascii=False,
        ).encode()
    labels = (
        [name_single]
        if name_single
        else (
            ["Sales", "Cost", "Profit"]
            if row.kind == "ledger"
            else ["Inflow", "Outflow", "Net"]
        )
    )
    records = [
        ["Breakdown", "Label"]
        + [s + " (INR)" for s in labels]
        + ([] if name_single else ["Margin"])
    ]
    tables = [
        ("Summary", {"All": data["total"]}),
        ("Month", data["months"]),
        ("Product" if row.kind in ("ledger", "sales") else "Category", data["groups"]),
        *data.get("factors", {}).items(),
    ]
    for name, table in tables:
        for key, amount in table.items():
            records.append(
                [
                    safe_cell(name),
                    safe_cell(key),
                    *[f"{Decimal(x)/100:.2f}" for x in amount[:3]],
                    *([] if name_single else [amount[3] or ""]),
                ]
            )
    if fmt == "csv":
        buf = StringIO()
        csv.writer(buf).writerows(records)
        return buf.getvalue().encode("utf-8-sig")
    html = (
        "<!doctype html><meta charset=utf-8><title>Financial report</title><h1>"
        + escape(row.title)
        + '</h1><table border="1" cellpadding="8">'
    )
    for i, line in enumerate(records):
        tag = "th" if i == 0 else "td"
        html += (
            "<tr>" + "".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in line) + "</tr>"
        )
    return (html + "</table>").encode()


class Delivery(BaseModel):
    recipient: EmailStr
    subject: str = Field(min_length=1, max_length=120, pattern=r"^[^\r\n]+$")
    formats: list[Literal["pdf", "xlsx", "csv", "json", "html"]] = Field(
        min_length=1, max_length=5
    )
    chart: bool = False


def install(app, owner, owned_report, throttle, session):
    @app.post("/api/convert")
    def convert(
        fmt: Literal["pdf", "xlsx", "json", "html", "csv"],
        file: UploadFile = File(...),
        report_id: str = "",
        user=Depends(owner),
        db=Depends(session),
    ):
        from api.analysis import read
        from api.schema import Report
        from io import BytesIO
        from zipfile import ZipFile, ZIP_DEFLATED
        from fastapi import Response
        from services.export_service import ExportService

        throttle("convert:" + user.id)
        report = None
        if report_id:
            report = db.get(Report, report_id)
            if not report or report.owner != user.id:
                raise HTTPException(404, "Report unavailable.")
        frame, _ = read(file)
        if fmt == "pdf" and (len(frame) > 50 or len(frame.columns) > 6):
            raise HTTPException(
                422,
                "For more than 50 rows or six columns, choose Excel, CSV, JSON or HTML.",
            )
        if fmt in ("csv", "xlsx"):
            frame = frame.map(lambda v: safe_cell(v) if isinstance(v, str) else v)
            frame.columns = [safe_cell(c) for c in frame.columns]
        if fmt == "html":
            content = (
                "<!doctype html><meta charset=utf-8>"
                + frame.to_html(index=False, escape=True)
            ).encode()
        elif fmt == "json":
            content = frame.to_json(
                orient="records", date_format="iso", force_ascii=False
            ).encode()
        elif fmt == "csv":
            content = frame.to_csv(index=False).encode("utf-8-sig")
        else:
            content = ExportService().export_data(
                frame, "excel" if fmt == "xlsx" else "pdf", "Source"
            )
        mime = MIME[fmt]
        name = "source." + fmt
        if report:
            buf = BytesIO()
            with ZipFile(buf, "w", ZIP_DEFLATED) as bundle:
                bundle.writestr(name, content)
                bundle.writestr("report." + fmt, render(report, fmt))
            content = buf.getvalue()
            mime = "application/zip"
            name = "export.zip"
        return Response(
            content,
            media_type=mime,
            headers={"Content-Disposition": 'attachment; filename="' + name + '"'},
        )

    @app.post("/api/reports/{report_id}/email")
    def send(data: Delivery, row=Depends(owned_report), user=Depends(owner)):
        if not identity.verified(user):
            raise HTTPException(403, "Verify your email first.")
        allowed = {user.email.lower()} | {
            v.strip().lower()
            for v in os.getenv("PORTAL_REPORT_RECIPIENTS", "").split(",")
            if v.strip()
        }
        if data.recipient.lower() not in allowed:
            raise HTTPException(
                403, "Use your verified address or an approved recipient."
            )
        if not identity.mail_enabled():
            raise HTTPException(503, "Email is disabled.")
        throttle("delivery:" + user.id)
        msg = EmailMessage()
        msg["To"] = data.recipient
        msg["Subject"] = data.subject
        msg.set_content("Attached is your financial report: " + row.title)
        if data.chart:
            rows = sorted(row.snapshot["months"].items())[-12:]
            idx = 0 if row.kind in SINGLE else 2
            peak = max([abs(values[idx]) for _, values in rows] + [1])
            bars = "".join(
                f"<p>{escape(month)} &nbsp; {Decimal(vals[idx])/100:.2f} INR</p><div style='background:#087978;height:9px;width:{abs(vals[idx])*100/peak:.1f}%'></div>"
                for month, vals in rows
            )
            msg.add_alternative(
                "<h2>"
                + escape(row.title)
                + "</h2><p>Monthly "
                + SINGLE.get(row.kind, "net")
                + ", bar length shows magnitude</p>"
                + bars,
                subtype="html",
            )
        for fmt in dict.fromkeys(data.formats):
            major, minor = MIME[fmt].split("/")
            msg.add_attachment(
                render(row, fmt),
                maintype=major,
                subtype=minor,
                filename="report." + fmt,
            )
        if len(msg.as_bytes()) > 12000000:
            raise HTTPException(413, "Choose fewer attachments.")
        try:
            identity.send_message(msg)
        except Exception:
            raise HTTPException(503, "Mail service unavailable.") from None
        return {"ok": True}

    @app.post("/api/pdf/extract")
    def extract(file: UploadFile = File(...), user=Depends(owner)):
        throttle("pdf:" + user.id)
        raw = file.file.read(LIMIT + 1)
        if len(raw) > LIMIT or not raw.startswith(b"%PDF-"):
            raise HTTPException(422, "Choose a PDF under 5 MB.")
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    os.path.join(os.path.dirname(__file__), "pdf_worker.py"),
                ],
                input=raw,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=14,
                check=True,
                env={
                    "PATH": os.environ.get("PATH", ""),
                    "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                },
            )
            return json.loads(proc.stdout)
        except (subprocess.SubprocessError, ValueError, OSError):
            raise HTTPException(
                422, "Choose a readable, unencrypted text PDF of up to 20 pages."
            ) from None
