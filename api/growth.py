"""Opt-in referrals, onboarding, sandbox commissions and cohort metrics."""

from collections import Counter, defaultdict
import secrets
from typing import Literal
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func, exists
from sqlalchemy.orm import object_session
from api import identity, google_login, billing
from api.schema import (
    Account,
    Partner,
    Welcome,
    GoogleLink,
    Invoice,
    Refund,
    Subscription,
    Report,
    Identity,
    Plan,
    now,
)


def welcome(db, user, code):
    partner = db.scalar(select(Partner).where(Partner.code == code)) if code else None
    if partner and (
        partner.owner == user.id
        or not identity.verified(db.get(Account, partner.owner))
    ):
        partner = None
    db.add(
        Welcome(
            owner=user.id,
            referrer=partner.owner if partner else None,
            commission=(
                partner.percent if partner and partner.status == "approved" else 0
            ),
        )
    )


def qualified():
    return (
        select(Welcome.owner)
        .join(Identity, Welcome.owner == Identity.owner)
        .where(
            Identity.verified.is_not(None),
            Identity.blocked.is_(False),
            exists().where(Report.owner == Welcome.owner),
        )
    )


def bonus(user):
    db = object_session(user)
    if not db.get(Partner, user.id) or not identity.verified(user):
        return 0
    return len(
        db.scalars(qualified().where(Welcome.referrer == user.id).limit(5)).all()
    )


def sales(db, referrer=None):
    query = (
        select(
            Subscription.owner,
            Invoice.issued,
            Invoice.details,
            Refund.status,
            Welcome.commission,
            Welcome.referrer,
        )
        .select_from(Invoice)
        .join(Subscription, Subscription.id == Invoice.sub)
        .outerjoin(Refund, Refund.invoice == Invoice.id)
        .outerjoin(Welcome, Welcome.owner == Subscription.owner)
        .order_by(Invoice.issued, Invoice.id)
    )
    if referrer:
        query = query.where(Welcome.referrer == referrer)
    seen = set()
    for uid, date, d, status, percent, source in db.execute(query):
        if d["terms"]["mode"] != "test":
            continue
        gross = d["terms"]["amount"]
        net = 0 if status == "processed" else gross
        credit = (net * (percent or 0) + 50) // 100 if uid not in seen else 0
        yield uid, date.strftime("%Y-%m"), gross, net, credit, source
        seen.add(uid)


class Step(BaseModel):
    goal: Literal["ledger", "bank", "loan", "skip"]
    finished: bool = Field(strict=True)


class Decision(BaseModel):
    status: Literal["approved", "declined"]
    percent: int = Field(strict=True, ge=0, le=50)


def dashboard(db, origin):
    joined = {
        u: d.strftime("%Y-%m")
        for u, d in db.execute(select(Account.id, Account.created))
    }
    counts = Counter(joined.values())
    active = defaultdict(set)
    for uid, date in db.execute(select(Report.owner, Report.created)):
        active[date.strftime("%Y-%m")].add(uid)
    revenue = defaultdict(Counter)
    buyers = defaultdict(set)
    partner_credit = Counter()
    for uid, m, gross, net, credit, source in sales(db):
        revenue[m].update(gross=gross, net=net, commission=credit)
        if net:
            buyers[m].add(uid)
        if source:
            partner_credit[source] += credit
    rows = []
    today = now()
    for delta in range(12):
        year, offset = divmod(today.year * 12 + today.month - 1 - delta, 12)
        m = f"{year:04}-{offset+1:02}"
        y, mo = map(int, m.split("-"))
        prior = f"{y if mo>1 else y-1}-{mo-1 if mo>1 else 12:02}"
        rows.append(
            dict(
                month=m,
                joined=counts[m],
                active=len(active[m]),
                prior=len(active[prior]),
                retained=len(active[prior] & active[m]),
                buyers=len(buyers[m]),
                gross=revenue[m]["gross"],
                net=revenue[m]["net"],
                commission=revenue[m]["commission"],
            )
        )
    invites = Counter(
        db.scalars(select(Welcome.referrer).where(Welcome.referrer.is_not(None)))
    )
    partners = [
        dict(
            id=p.owner,
            email=email,
            status=p.status,
            percent=p.percent,
            signups=invites[p.owner],
            commission=partner_credit[p.owner],
        )
        for p, email in db.execute(select(Partner, Account.email).join(Account))
    ]
    return dict(
        rows=rows,
        partners=partners,
        accounts=len(joined),
        referred=sum(invites.values()),
        onboarded=db.scalar(
            select(func.count())
            .select_from(Welcome)
            .where(Welcome.finished, Welcome.goal != "skip")
        ),
        activated=db.scalar(select(func.count(func.distinct(Report.owner)))),
        checks=dict(
            https=origin.startswith("https://"),
            google=google_login.enabled(origin),
            email=identity.mail_enabled(),
            pricing=bool(db.scalar(select(Plan.code).where(Plan.active))),
            payments_off=billing.mode() == "off",
            live_disabled=billing.mode() != "live",
        ),
    )


def install(app, session, owner, origin):
    @app.get("/api/growth")
    def read(user=Depends(owner), db=Depends(session)):
        row = db.get(Welcome, user.id)
        partner = db.get(Partner, user.id)
        return dict(
            show=bool(row and not row.finished),
            goal=row.goal if row else "",
            linked=bool(
                db.scalar(select(GoogleLink.subject).where(GoogleLink.owner == user.id))
            ),
            code=partner.code if partner else "",
            status=partner.status if partner else "",
            percent=partner.percent if partner else 0,
            bonus=bonus(user),
            referrals=db.scalar(
                select(func.count())
                .select_from(Welcome)
                .where(Welcome.referrer == user.id)
            ),
            commission=sum(r[4] for r in sales(db, user.id)) if partner else 0,
        )

    @app.post("/api/welcome")
    def update(data: Step, user=Depends(owner), db=Depends(session)):
        db.refresh(user, with_for_update=True)
        row = db.get(Welcome, user.id) or Welcome(owner=user.id)
        row.goal = data.goal
        row.finished = data.finished
        db.add(row)
        db.commit()
        return {"ok": True}

    @app.post("/api/partner/{action}")
    def join(
        action: Literal["create", "apply"], user=Depends(owner), db=Depends(session)
    ):
        db.refresh(user, with_for_update=True)
        if not identity.verified(user):
            raise HTTPException(403, "Verify your email first.")
        partner = db.get(Partner, user.id)
        if not partner:
            partner = Partner(
                owner=user.id, code=secrets.token_urlsafe(15), status="referral"
            )
            db.add(partner)
        if action == "apply" and partner.status == "referral":
            partner.status = "pending"
        db.commit()
        return {"ok": True}

    @app.get("/api/admin/growth")
    def stats(user=Depends(owner), db=Depends(session)):
        identity.administrator(user)
        return dashboard(db, origin)

    @app.post("/api/admin/partner/{key}")
    def decide(key: str, data: Decision, user=Depends(owner), db=Depends(session)):
        identity.administrator(user)
        p = db.get(Partner, key, with_for_update=True)
        if not p or key == user.id or p.status == "referral":
            raise HTTPException(403, "Application unavailable.")
        if data.status == "approved" and not data.percent:
            raise HTTPException(422, "Set a positive percentage.")
        p.status = data.status
        p.percent = data.percent if data.status == "approved" else 0
        db.commit()
        return {"ok": True}
