"""Import diagnostics, safe template labels and delegated administration."""

import csv
import os
from datetime import datetime, date
from io import BytesIO, StringIO
from typing import Literal
from fastapi import Depends, HTTPException, Response
from openpyxl import Workbook
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from api import identity
from api.schema import Account, Guide, Grant, GuideAudit, ImportCount
from api.analysis import FORMATS, SINGLE
from services.inr_report import paise

DEFAULT = {
    "sales": ["Date", "Sales", "Product"],
    "expense": ["Date", "Expense", "Category"],
    "ledger": ["Date", "Sales", "Cost", "Product"],
    "bank": ["Date", "Description", "Debit", "Credit"],
}
SAMPLE = {
    "sales": [["2027-01-05", 12500, "Consulting"], ["2027-02-02", 7500, "Support"]],
    "expense": [["2027-01-05", 3200, "Rent"], ["2027-02-02", 450, "Travel"]],
    "ledger": [
        ["2027-01-02", 10000, 6000, "Consulting"],
        ["2027-02-12", 5000, 3000, "Support"],
    ],
    "bank": [
        ["15/01/2027", "Client payment", 0, 15000],
        ["17/02/2027", "Rent", 6000, 0],
    ],
}


def count(db, key):
    db.execute(
        insert(ImportCount)
        .values(code=key, n=1)
        .on_conflict_do_update(
            index_elements=[ImportCount.code], set_={"n": ImportCount.n + 1}
        )
    )
    db.commit()


def formats(values):
    valid = set(FORMATS)
    for raw in values:
        if isinstance(raw, date):
            continue
        for key in list(valid):
            try:
                datetime.strptime(str(raw).strip(), FORMATS[key])
            except ValueError:
                valid.remove(key)
        if not valid:
            break
    return sorted(valid)


def issues(frame, kind, cols, pattern, extra):
    if (
        not isinstance(cols, list)
        or len(cols) not in ((2, 3) if kind in SINGLE else (4,))
        or not all(isinstance(c, str) and c in frame for c in cols)
        or len(set(cols)) != len(cols)
        or pattern not in FORMATS
    ):
        return []
    add = []
    if isinstance(extra, dict):
        for k in ["sales", "cost"]:
            if isinstance(extra.get(k), list):
                add.extend(c for c in extra[k][:8] if isinstance(c, str) and c in frame)
    bank = kind == "bank"
    amounts = cols[1:2] if kind in SINGLE else cols[2:] if bank else cols[1:3] + add
    errors = []
    for i, row in enumerate(
        frame[[cols[0]] + amounts].itertuples(index=False, name=None), 2
    ):
        if pattern not in formats([row[0]]):
            errors.append([i, cols[0], "date"])
        vals = []
        for col, x in zip(amounts, row[1:]):
            try:
                vals.append(0 if bank and not str(x).strip() else paise(x))
            except ValueError:
                errors.append([i, col, "amount"])
        if bank and len(vals) == 2 and bool(vals[0]) == bool(vals[1]):
            errors.append([i, "Debit / Credit", "pair"])
        if len(errors) >= 100:
            break
    return errors[:100]


class Edit(BaseModel):
    kind: Literal["bank", "ledger", "sales", "expense"]
    headers: list[str] = Field(min_length=3, max_length=4)
    en: str = Field(max_length=450)
    hi: str = Field(max_length=450)


class Role(BaseModel):
    target: str = Field(max_length=36)
    grant: bool


def roots():
    return os.getenv("PORTAL_ADMIN_IDS", "").split(",")


def guides(db):
    return {
        **{k: dict(headers=v, en="", hi="") for k, v in DEFAULT.items()},
        **{g.kind: g.content for g in db.scalars(select(Guide))},
    }


def install(app, owner, session):
    @app.get("/api/guides")
    def get(user=Depends(owner), db=Depends(session)):
        return guides(db)

    @app.get("/api/templates/{kind}/{fmt}")
    def template(
        kind: Literal["bank", "ledger", "sales", "expense"],
        fmt: Literal["csv", "xlsx"],
        user=Depends(owner),
        db=Depends(session),
    ):
        rows = [guides(db)[kind]["headers"], *SAMPLE[kind]]
        if fmt == "csv":
            s = StringIO()
            csv.writer(s).writerows(rows)
            raw = s.getvalue().encode("utf-8-sig")
        else:
            w = Workbook()
            for row in rows:
                w.active.append(row)
            b = BytesIO()
            w.save(b)
            raw = b.getvalue()
        return Response(
            raw,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{kind}.{fmt}"'},
        )

    @app.get("/api/admin/imports")
    def dashboard(user=Depends(owner), db=Depends(session)):
        identity.administrator(user)
        grants = set(db.scalars(select(Grant.owner)))
        return dict(
            root=user.id in roots(),
            guides=guides(db),
            counts={x.code: x.n for x in db.scalars(select(ImportCount))},
            accounts=[
                dict(
                    id=a.id,
                    email=a.email,
                    verified=identity.verified(a),
                    role=(
                        "root"
                        if a.id in roots()
                        else "admin" if a.id in grants else "user"
                    ),
                )
                for a in db.scalars(select(Account).order_by(Account.email))
            ],
            audit=[
                dict(at=x.at, actor=x.actor, action=x.action, target=x.target)
                for x in db.scalars(
                    select(GuideAudit).order_by(GuideAudit.at.desc()).limit(50)
                )
            ],
        )

    @app.post("/api/admin/guides")
    def edit(body: Edit, user=Depends(owner), db=Depends(session)):
        identity.administrator(user)
        headers = [s.strip() for s in body.headers]
        if (
            len(headers) != len(DEFAULT[body.kind])
            or len(set(s.casefold() for s in headers)) != len(headers)
            or any(
                not s or len(s) > 50 or not s[0].isalnum() or not s.isprintable()
                for s in headers
            )
        ):
            raise HTTPException(
                422,
                "Use distinct headings starting with a letter or number (up to 50 characters).",
            )
        db.merge(
            Guide(kind=body.kind, content=dict(headers=headers, en=body.en, hi=body.hi))
        )
        db.add(GuideAudit(actor=user.id, action="template", target=body.kind))
        db.commit()
        return {"ok": True}

    @app.post("/api/admin/grants")
    def role(body: Role, user=Depends(owner), db=Depends(session)):
        identity.administrator(user)
        if user.id not in roots() or body.target in roots():
            raise HTTPException(
                403, "Only configured administrators can manage delegated roles."
            )
        a = db.get(Account, body.target, with_for_update=True)
        if not a or (body.grant and not identity.verified(a)):
            raise HTTPException(422, "Select a verified active account.")
        old = db.get(Grant, a.id)
        if body.grant and not old:
            db.add(Grant(owner=a.id))
        elif not body.grant and old:
            db.delete(old)
        else:
            raise HTTPException(409, "Refresh the account list.")
        db.add(
            GuideAudit(
                actor=user.id, action="grant" if body.grant else "revoke", target=a.id
            )
        )
        db.commit()
        return {"ok": True}
