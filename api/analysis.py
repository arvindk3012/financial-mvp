"""Read uploads in memory. Store only aggregates, never the original statement."""

import csv
from collections import defaultdict
from hashlib import sha256
from io import BytesIO, StringIO
from zipfile import ZipFile

import pandas as pd
from openpyxl import load_workbook
from fastapi import HTTPException
from services.bank import statement
from api.intelligence import classify
from services.inr_report import calculate, spikes, money, paise

FORMATS = {"ISO": "%Y-%m-%d", "DMY": "%d/%m/%Y", "DASH": "%d-%m-%Y", "MDY": "%m/%d/%Y"}
LIMIT = 5_000_000
MAX_AMOUNT = 999_999_999_999_999


def read(upload):
    raw = upload.file.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise HTTPException(413, "Choose a file under 5 MB.")
    try:
        name = upload.filename.lower()
        if name.endswith(".csv"):
            rows = csv.reader(StringIO(raw.decode("utf-8-sig")), strict=True)
        elif name.endswith(".xlsx"):
            with ZipFile(BytesIO(raw)) as archive:
                if (
                    len(archive.infolist()) > 500
                    or sum(i.file_size for i in archive.infolist()) > 25_000_000
                ):
                    raise ValueError()
            book = load_workbook(
                BytesIO(raw), read_only=True, data_only=False, keep_links=False
            )
            sheet = book.worksheets[0]
            if (sheet.max_row or 0) > 10001 or (sheet.max_column or 0) > 50:
                raise ValueError()

            def sheet_rows():
                for cells in sheet.iter_rows():
                    if any(c.data_type in ("f", "e") for c in cells):
                        raise HTTPException(
                            422,
                            "Replace spreadsheet formulas and errors with values before importing.",
                        )
                    yield [c.value for c in cells]

            rows = sheet_rows()
        else:
            raise HTTPException(415, "Choose a CSV or XLSX file.")
        columns = [str(c or "").strip() for c in next(rows)]
        if (
            not 2 <= len(columns) <= 50
            or len(set(columns)) != len(columns)
            or not all(columns)
        ):
            raise HTTPException(422, "Provide 2–50 unique, nonempty column headings.")
        records = []
        for row in rows:
            if not row:
                continue
            if (
                any("\x00" in str(v) for v in row)
                or len(row) != len(columns)
                or len(records) >= 10000
                or any(len(str(v)) > 500 for v in row)
            ):
                raise ValueError()
            records.append(["" if v is None else v for v in row])
        if not records:
            raise ValueError()
        frame = pd.DataFrame(records, columns=columns, dtype=object)
        return frame, dict(
            columns=columns,
            rows=len(frame),
            duplicates=int(frame.duplicated().sum()),
            digest=sha256(raw).hexdigest(),
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            422,
            "Check the first sheet, file format and row widths. Limit 10,000 rows, 500 characters per cell. Export formulas as values.",
        ) from None
    finally:
        if "book" in locals():
            book.close()


SINGLE = {"sales": "Sales", "expense": "Expenses"}


def standalone(frame, fields, pattern):
    """A single measured series. Never infer a missing side of a ledger."""
    if (
        not isinstance(fields, list)
        or len(fields) not in (2, 3)
        or not all(isinstance(c, str) and c in frame for c in fields)
        or len(set(fields)) != len(fields)
        or pattern not in FORMATS
    ):
        raise HTTPException(
            422, "Choose distinct date and amount columns and an optional group."
        )
    months, groups = defaultdict(int), defaultdict(int)
    for pos, row in enumerate(frame[fields].itertuples(index=False, name=None), 2):
        try:
            month = pd.to_datetime(
                row[0], format=FORMATS[pattern], errors="raise"
            ).strftime("%Y-%m")
            amount = paise(row[1])
        except (ValueError, TypeError, OverflowError):
            raise HTTPException(
                422, f"Check date and INR amount at row {pos}."
            ) from None
        months[month] += amount
        if len(fields) == 3:
            label = str(row[2]).strip() or "Unassigned"
            if len(label) > 160 or not label.isprintable():
                raise HTTPException(
                    422, f"Use a printable group up to 160 characters at row {pos}."
                )
            groups[label] += amount
    total = sum(months.values())
    if total > MAX_AMOUNT:
        raise HTTPException(422, "Amount exceeds workbook precision.")
    return dict(
        total=[total],
        rows=len(frame),
        months={k: [v] for k, v in sorted(months.items())},
        groups={k: [v] for k, v in groups.items()},
    )


def analyze(frame, kind, fields, pattern):
    if kind in SINGLE:
        return standalone(frame, fields, pattern)
    if (
        not isinstance(fields, list)
        or len(fields) != 4
        or not all(isinstance(f, str) and f in frame for f in fields)
        or len(set(fields)) != 4
        or pattern not in FORMATS
    ):
        raise HTTPException(422, "Choose four distinct columns and a date format.")
    try:
        if kind == "ledger":
            report = calculate(frame, *fields, FORMATS[pattern])
            if any(
                len(name) > 160 or any(ord(c) < 32 for c in name)
                for name in report["Product"]
            ):
                raise ValueError()
            output = dict(
                total=report["Total"]["All"],
                months=report["Month"],
                groups=report["Product"],
                alerts=spikes(report),
            )
        else:
            data = statement(frame, fields, FORMATS[pattern])

            def amounts(rows):
                incoming, outgoing = int(sum(rows.Credit)), int(sum(rows.Debit))
                return [incoming, outgoing, incoming - outgoing, None]

            output = dict(
                total=amounts(data),
                expense_estimates=classify(data, frame[fields[1]]),
                months={k: amounts(g) for k, g in data.groupby("Month")},
                groups={k: amounts(g) for k, g in data.groupby("Category")},
                alerts=[],
            )
        if max(output["total"][:2]) > MAX_AMOUNT:
            raise HTTPException(422, "Amount exceeds workbook precision.")
        for key in ("groups", "months"):
            if any(
                sum(v[i] for v in output[key].values()) != output["total"][i]
                for i in range(3)
            ):
                raise HTTPException(422, "Unable to reconcile the report.")
        return dict(output, rows=len(frame))
    except (ValueError, TypeError, OverflowError, ArithmeticError) as exc:
        detail = str(exc)
        if not detail.startswith(("Check date and INR", "Check data row")):
            detail = "Review selected columns, dates, product labels and amounts."
        raise HTTPException(422, detail) from None


def export_data(report, fmt):
    from services.inr_report import pdf, workbook

    snap = report.snapshot
    if report.kind == "ledger":
        data = {
            "Total": {"All": snap["total"]},
            "Month": snap["months"],
            "Product": snap["groups"],
        }
        return (pdf if fmt == "pdf" else workbook)(data, snap["brand"])
    name = SINGLE.get(report.kind)
    labels = [name] if name else ["Inflow", "Outflow", "Net"]
    tables = [
        ("Summary", {"All": snap["total"]}),
        ("Month", snap["months"]),
        ("Product" if report.kind == "sales" else "Category", snap["groups"]),
    ]
    tables = [(k, v) for k, v in tables if v]
    out = BytesIO()
    if fmt == "xlsx":
        from openpyxl import Workbook

        book = Workbook()
        book.remove(book.active)
        for title, values in tables:
            sheet = book.create_sheet(title)
            sheet.append([title] + [label + " (INR)" for label in labels])
            for key, line in values.items():
                sheet.append([key] + [v / 100 for v in line[:3]])
                sheet.cell(sheet.max_row, 1).data_type = "s"
            for column in "ABCD":
                sheet.column_dimensions[column].width = 23
        book.save(out)
    else:
        from reportlab.pdfgen.canvas import Canvas

        positions = (625,) if name else (320, 470, 625)
        doc = Canvas(out, pagesize=(680, 720))
        for title, values in tables:
            for n, (key, line) in enumerate(values.items()):
                if n % 24 == 0:
                    if n:
                        doc.showPage()
                    doc.setFont("Helvetica-Bold", 15)
                    doc.drawString(
                        35, 672, (name or "Cash flow") + " in INR / " + title
                    )
                    doc.setFont("Helvetica", 11)
                    for x, label in zip(positions, labels):
                        doc.drawRightString(x, 638, label)
                y = 611 - (n % 24) * 24
                doc.drawString(35, y, key)
                for x, v in zip(positions, line):
                    doc.drawRightString(x, y, money(v).replace("₹", ""))
            doc.showPage()
        doc.save()
    return out.getvalue()
