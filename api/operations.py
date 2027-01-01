"""Customer service and subscription operations."""

import re
from datetime import timedelta
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy import select
from api import billing, identity, tax, advisor
from api.schema import (
    Account,
    Plan,
    Subscription,
    Invoice,
    Trial,
    TrialOffer,
    Ticket,
    Refund,
    Buyer,
    now,
)


class Offer(BaseModel):
    days: int = Field(strict=True, ge=0, le=90)
    quota: int = Field(strict=True, ge=10, le=10000)


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=1500, pattern=r"\S")


class Reply(Message):
    closed: bool


class Reason(BaseModel):
    text: str = Field(min_length=1, max_length=500, pattern=r"\S")


def settings(db):
    offer = db.get(TrialOffer, 1)
    return dict(days=offer.days, quota=offer.quota) if offer else dict(days=0, quota=10)


def ticket_list(db, uid=None):
    query = select(Ticket, Account.email).join(Account).order_by(Ticket.created.desc())
    if uid:
        query = query.where(Ticket.owner == uid)
    return [
        dict(id=t.id, question=t.question, reply=t.reply, closed=t.closed, email=email)
        for t, email in db.execute(query)
    ]


def process(db, invoice, row, action):
    # Reserve before the external call. Ambiguous results must never cause an automatic retry.
    if (
        billing.mode() != "test"
        or invoice.details["terms"]["mode"] != "test"
        or not re.fullmatch(r"pay_[a-zA-Z0-9]+", invoice.payment)
    ):
        raise HTTPException(409, "Requires a test payment and test credentials.")
    path = "payments/" + invoice.payment + "/refund"
    amount = invoice.details["terms"]["amount"]
    if action == "approve":
        if row.status != "requested":
            raise HTTPException(409, "Already handled.")
        row.status = "review"
        db.commit()
        result = billing.provider(
            path, dict(amount=amount, speed="normal", notes=dict(invoice=invoice.id))
        )
    else:
        if row.status != "pending" or not row.remote:
            raise HTTPException(409, "No pending provider refund.")
        result = billing.provider(path + "s/" + row.remote)
    if (
        not isinstance(result, dict)
        or result.get("payment_id") != invoice.payment
        or result.get("amount") != amount
        or result.get("currency") != "INR"
        or not re.fullmatch(r"rfnd_[a-zA-Z0-9]+", result.get("id") or "")
        or (row.remote and result["id"] != row.remote)
        or result.get("status") not in ("processed", "failed", "pending")
    ):
        raise HTTPException(502, "Refund requires reconciliation.")
    row.remote = result["id"]
    row.status = result["status"]


def install_operations(app, session, owner, admin, throttle):
    @app.get("/api/pricing")
    def pricing(db=Depends(session)):
        plans = db.scalars(select(Plan).where(Plan.active).order_by(Plan.amount)).all()
        limits = dict(
            db.execute(
                select(advisor.AIAllowance.tier, advisor.AIAllowance.allowance)
            ).all()
        )
        return dict(
            plans=plans,
            ai_limits={p.code: limits.get("plan:" + p.code, 30) for p in plans},
            offer=settings(db),
        )

    @app.get("/api/service")
    def service(user=Depends(owner), db=Depends(session)):
        trial = db.get(Trial, user.id)
        buyer = db.get(Buyer, user.id)
        rows = db.execute(
            select(Invoice, Refund)
            .join(Subscription, Invoice.sub == Subscription.id)
            .outerjoin(Refund, Refund.invoice == Invoice.id)
            .where(Subscription.owner == user.id)
            .order_by(Invoice.issued.desc())
        )
        return dict(
            profile=buyer.profile if buyer else {},
            offer=settings(db),
            expires=trial.expires if trial else None,
            eligible=not trial
            and not billing.subscription(db, user.id)
            and identity.verified(user),
            tickets=ticket_list(db, user.id),
            payments=[
                dict(
                    id=i.id,
                    date=i.issued,
                    amount=i.details["terms"]["amount"],
                    status=r.status if r else None,
                )
                for i, r in rows
                if i.details["terms"]["mode"] == "test"
            ],
        )

    @app.post("/api/service/profile")
    def profile(data: tax.Profile, user=Depends(owner), db=Depends(session)):
        if (
            (data.gstin and data.gstin[:2] != data.state)
            or not data.address.strip()
            or not data.name.strip()
        ):
            raise HTTPException(400, "Check billing address and GST state.")
        db.merge(Buyer(owner=user.id, profile=data.model_dump()))
        db.commit()
        return {"ok": True}

    @app.post("/api/service/trial")
    def trial(user=Depends(owner), db=Depends(session)):
        db.refresh(user, with_for_update=True)
        offer = settings(db)
        if (
            not identity.verified(user)
            or not offer["days"]
            or db.get(Trial, user.id)
            or billing.subscription(db, user.id)
        ):
            raise HTTPException(409, "Trial unavailable.")
        db.add(
            Trial(
                owner=user.id,
                quota=offer["quota"],
                expires=now() + timedelta(days=offer["days"]),
            )
        )
        db.commit()
        return {"ok": True}

    @app.post("/api/service/tickets")
    def open_ticket(data: Message, user=Depends(owner), db=Depends(session)):
        throttle("ticket:" + user.id)
        db.add(Ticket(owner=user.id, question=data.text.strip()))
        db.commit()
        return {"ok": True}

    @app.post("/api/service/refunds/{key}")
    def request(key: str, data: Reason, user=Depends(owner), db=Depends(session)):
        inv = db.scalar(
            select(Invoice)
            .join(Subscription)
            .where(Invoice.id == key, Subscription.owner == user.id)
            .with_for_update()
        )
        if not inv or inv.details["terms"]["mode"] != "test":
            raise HTTPException(404, "Test invoice unavailable.")
        if db.get(Refund, key):
            raise HTTPException(409, "Refund already requested.")
        db.add(Refund(invoice=key, reason=data.text.strip(), status="requested"))
        db.commit()
        return {"ok": True}

    @app.get("/api/admin/service")
    def operations(user=Depends(admin), db=Depends(session)):
        payments = list(db.scalars(select(Invoice)))
        gross = sum(
            i.details["terms"]["amount"]
            for i in payments
            if i.details["terms"]["mode"] == "test"
        )
        refunds = [
            dict(
                id=r.invoice,
                reason=r.reason,
                status=r.status,
                remote=r.remote,
                payment=i.payment,
                buyer=i.details["business"],
                amount=i.details["terms"]["amount"],
            )
            for r, i in db.execute(
                select(Refund, Invoice).join(Invoice).order_by(Refund.created.desc())
            )
        ]
        refunded = sum(r["amount"] for r in refunds if r["status"] == "processed")
        return dict(
            offer=settings(db),
            tickets=ticket_list(db),
            refunds=refunds,
            gross=gross,
            refunded=refunded,
            net=gross - refunded,
            trials=len(
                db.scalars(select(Trial.owner).where(Trial.expires > now())).all()
            ),
            active=len(
                db.scalars(
                    select(Subscription.id).where(
                        Subscription.status == "active", Subscription.until > now()
                    )
                ).all()
            ),
        )

    @app.post("/api/admin/offer")
    def edit(data: Offer, user=Depends(admin), db=Depends(session)):
        db.merge(TrialOffer(id=1, **data.model_dump()))
        db.commit()
        return {"ok": True}

    @app.post("/api/admin/tickets/{key}")
    def respond(key: str, data: Reply, user=Depends(admin), db=Depends(session)):
        row = db.get(Ticket, key, with_for_update=True)
        if not row:
            raise HTTPException(404, "Unknown ticket.")
        row.reply = data.text.strip()
        row.closed = data.closed
        db.commit()
        return {"ok": True}

    @app.post("/api/admin/refunds/{key}/{action}")
    def refund(
        key: str,
        action: Literal["approve", "reject", "refresh"],
        user=Depends(admin),
        db=Depends(session),
    ):
        row = db.get(Refund, key, with_for_update=True)
        if not row:
            raise HTTPException(404, "Unknown refund.")
        inv = db.get(Invoice, key)
        if db.get(Subscription, inv.sub).owner == user.id:
            raise HTTPException(403, "Another administrator must review this request.")
        if action != "refresh":
            row.operator = user.id
        if action == "reject":
            if row.status != "requested":
                raise HTTPException(409, "Already handled.")
            row.status = "rejected"
        else:
            process(db, inv, row, action)
        db.commit()
        return {"status": row.status}
