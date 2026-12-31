"""Razorpay hosted subscriptions. All prices are integer paise."""

import os
import json
import hmac
import hashlib
import re
from datetime import datetime, timezone
from typing import Literal
from urllib.parse import urlparse
from io import BytesIO

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field, AwareDatetime
from sqlalchemy import select
from sqlalchemy.orm import object_session
from api.schema import Account, Plan, Coupon, Subscription, Invoice, now
from api.identity import verified
from api import tax
from api.schema import Trial, PlanChange

TERMINAL = {"cancelled", "expired", "completed", "rejected"}


class PlanData(BaseModel):
    code: str = Field(pattern=r"^[A-Z0-9_-]{2,32}$")
    name: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9 _-]{1,49}$")
    amount: int = Field(strict=True, ge=100, le=10000000)
    quota: int = Field(strict=True, ge=1, le=100000)
    period: Literal["monthly", "yearly"]
    active: bool


class CouponData(BaseModel):
    code: str = Field(pattern=r"^[A-Z0-9_-]{2,32}$")
    plan: str
    percent: int = Field(strict=True, ge=1, le=90)
    expires: AwareDatetime
    active: bool


class Choice(BaseModel):
    plan: str
    coupon: str = Field(default="", max_length=32)
    quote: str = ""


def mode():
    value = os.getenv("RAZORPAY_MODE", "off")
    if value != "test" or not all(
        os.getenv(k)
        for k in [
            "RAZORPAY_KEY_SECRET",
            "RAZORPAY_WEBHOOK_SECRET",
            "RAZORPAY_KEY_ID",
            "PORTAL_SELLER",
        ]
    ):
        return "off"
    return (
        value
        if os.environ["RAZORPAY_KEY_ID"].startswith("rzp_" + value + "_")
        else "off"
    )


def provider(path, body=None, *, method=None):
    if mode() == "off":
        raise HTTPException(503, "Billing is disabled.")
    try:
        response = httpx.request(
            method or ("POST" if body is not None else "GET"),
            "https://api.razorpay.com/v1/" + path,
            auth=(os.environ["RAZORPAY_KEY_ID"], os.environ["RAZORPAY_KEY_SECRET"]),
            json=body,
            timeout=15,
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            502, "Provider unavailable. Review subscription status before retrying."
        ) from None


def terms(db, choice):
    plan = db.get(Plan, choice.plan)
    if not plan or not plan.active:
        raise HTTPException(400, "Plan unavailable.")
    code = choice.coupon.strip().upper()
    percent = 0
    if code:
        coupon = db.get(Coupon, code)
        if (
            not coupon
            or coupon.plan != plan.code
            or not coupon.active
            or coupon.expires <= now()
        ):
            raise HTTPException(400, "Coupon unavailable for this plan.")
        percent = coupon.percent
    amount = (plan.amount * (100 - percent) + 50) // 100
    if amount < 100:
        raise HTTPException(400, "Discounted price too low.")
    result = dict(
        code=plan.code,
        name=plan.name,
        period=plan.period,
        quota=plan.quota,
        price=plan.amount,
        amount=amount,
        coupon=code,
        percent=percent,
        cycles=12 if plan.period == "monthly" else 5,
        mode=mode(),
    )
    result["quote"] = hashlib.sha256(
        json.dumps(result, sort_keys=True).encode()
    ).hexdigest()
    return result


def subscription(db, uid):
    return db.scalar(
        select(Subscription)
        .where(Subscription.owner == uid)
        .order_by(Subscription.created.desc())
        .limit(1)
    )


def current(user):
    row = subscription(object_session(user), user.id)
    if (
        row
        and row.until
        and row.until > now()
        and (row.terms["mode"] == "live" or mode() == "test")
    ):
        return row.terms
    trial = object_session(user).get(Trial, user.id)
    if trial and trial.expires > now():
        return dict(name="Trial", quota=trial.quota)
    return None


def public_sub(s):
    return (
        None
        if not s
        else dict(
            id=s.id,
            status=s.status,
            terms=s.terms,
            until=s.until,
            checkout=s.checkout if s.status == "created" else None,
        )
    )


def checkout(db, user, choice):
    db.refresh(user, with_for_update=True)
    if not verified(user):
        raise HTTPException(403, "Verify your email first.")
    selected = terms(db, choice)
    if mode() == "off":
        raise HTTPException(503, "Billing is disabled.")
    if selected["quote"] != choice.quote:
        raise HTTPException(409, "Review the latest price.")
    last = subscription(db, user.id)
    if last and (last.status not in TERMINAL or (last.until and last.until > now())):
        raise HTTPException(409, "A subscription already exists.")
    row = Subscription(owner=user.id, status="creating", terms=selected)
    db.add(row)
    db.flush()
    ref = row.id
    db.commit()
    try:
        plan = provider(
            "plans",
            dict(
                period=selected["period"],
                interval=1,
                item=dict(
                    name=selected["name"], currency="INR", amount=selected["amount"]
                ),
                notes={"portal": ref},
            ),
        )
        remote = provider(
            "subscriptions",
            dict(
                plan_id=plan["id"],
                total_count=selected["cycles"],
                quantity=1,
                customer_notify=1,
                notes={"portal": ref},
            ),
        )
        link = remote["short_url"]
        url = urlparse(link)
        if (
            url.scheme != "https"
            or url.hostname
            not in (
                "rzp.io",
                "rzp.co",
                "razorpay.com",
                "api.razorpay.com",
                "pages.razorpay.com",
            )
            or not re.fullmatch("sub_[a-zA-Z0-9]+", remote["id"])
        ):
            raise ValueError
        row.remote = remote["id"]
        row.plan_id = plan["id"]
        row.checkout = link
        row.status = "created"
        db.commit()
        return public_sub(row)
    except (HTTPException, KeyError, TypeError, ValueError):
        row.status = "review"
        db.commit()
        raise HTTPException(
            502, "Checkout could not be confirmed. Contact the administrator."
        ) from None


def cancel(db, row):
    if (
        not row
        or row.status
        not in ("created", "authenticated", "active", "pending", "halted", "paused")
        or row.terms["mode"] != mode()
    ):
        raise HTTPException(409, "Cancellation unavailable.")
    remote = provider(
        "subscriptions/" + row.remote + "/cancel", {"cancel_at_cycle_end": False}
    )
    if remote.get("id") != row.remote or remote.get("status") != "cancelled":
        raise HTTPException(502, "Cancellation not confirmed.")
    row.status = "cancelled"
    db.commit()
    return public_sub(row)


def receive(db, body, signature):
    if mode() == "off":
        raise HTTPException(503, "Billing is disabled.")
    expected = hmac.digest(
        os.environ["RAZORPAY_WEBHOOK_SECRET"].encode(), body, "sha256"
    ).hex()
    if not signature.isascii() or not hmac.compare_digest(expected, signature):
        raise HTTPException(403, "Signature mismatch.")
    try:
        data = json.loads(body)
        event = data["event"]
        if event not in {
            "subscription." + s
            for s in (
                "charged",
                "activated",
                "authenticated",
                "pending",
                "halted",
                "paused",
                "resumed",
                "cancelled",
                "completed",
                "expired",
            )
        }:
            return {"ignored": True}
        obj = data["payload"]["subscription"]["entity"]
        row = db.scalar(
            select(Subscription)
            .where(Subscription.remote == obj["id"])
            .with_for_update()
        )
        if not row:
            raise HTTPException(404, "Unknown subscription.")
        if event == "subscription.charged":
            payment_id = data["payload"]["payment"]["entity"]["id"]
            previous = db.scalar(
                select(Invoice.sub).where(Invoice.payment == payment_id)
            )
            if previous:
                if previous != row.id:
                    raise HTTPException(409, "Unexpected payment reference.")
                return {"duplicate": True}
        t = row.terms
        pending = db.get(PlanChange, row.id)
        switching = bool(
            pending
            and pending.provider_plan
            and pending.provider_plan == obj["plan_id"]
            and pending.status in ("review", "scheduled")
        )
        if switching:
            t = pending.target
        if t["mode"] != mode() or (obj["plan_id"] != row.plan_id and not switching):
            raise HTTPException(409, "Subscription mismatch.")
        stamp = int(data["created_at"])
        if event == "subscription.charged":
            p = data["payload"]["payment"]["entity"]
            if (
                p["status"] != "captured"
                or p["currency"] != "INR"
                or p["amount"] != t["amount"]
                or not p["id"]
            ):
                raise HTTPException(409, "Charge mismatch.")
            until = datetime.fromtimestamp(int(obj["current_end"]), timezone.utc)
            if switching:
                if until <= pending.effective or (row.until and until <= row.until):
                    raise HTTPException(409, "Invalid renewal window.")
                row.terms = t
                row.plan_id = pending.provider_plan
                db.delete(pending)
            buyer = db.get(Account, row.owner)
            invoice = Invoice(
                sub=row.id,
                payment=p["id"],
                issued=datetime.fromtimestamp(stamp, timezone.utc),
                details=dict(
                    terms=t,
                    gst=tax.snapshot(db, buyer, t["amount"]),
                    business=buyer.business,
                    seller=os.environ["PORTAL_SELLER"],
                    until=until.date().isoformat(),
                    provider_invoice=p.get("invoice_id"),
                ),
            )
            db.add(invoice)
            row.until = max(row.until, until) if row.until else until
        if row.status not in TERMINAL and (
            stamp >= row.event_time or obj["status"] in TERMINAL
        ):
            row.status = obj["status"]
            row.event_time = stamp
        db.commit()
        return {"ok": True}
    except (ValueError, KeyError, OverflowError, TypeError):
        raise HTTPException(400, "Malformed subscription event.") from None


def invoice_pdf(invoice):
    from reportlab.pdfgen.canvas import Canvas
    from services.inr_report import money

    buf = BytesIO()
    doc = Canvas(buf, pagesize=(600, 760))
    d = invoice.details
    t = d["terms"]
    doc.setFillColorRGB(0.04, 0.3, 0.29)
    doc.setFont("Helvetica-Bold", 21)
    doc.drawString(
        42, 695, ("TEST / " if t["mode"] == "test" else "") + "Subscription invoice"
    )
    doc.setFont("Helvetica", 11)
    for i, (label, value) in enumerate(
        [
            ("Invoice number", invoice.id),
            ("Issued (UTC)", invoice.issued.date()),
            ("Seller", d["seller"]),
            ("Bill to", d["business"]),
            ("Plan", t["name"] + " / " + t["period"]),
            ("List price", money(t["price"])),
            ("Coupon", t["coupon"] or "None"),
            ("Discount", money(t["price"] - t["amount"])),
            ("Paid", money(t["amount"])),
            ("Service through", d["until"]),
            ("Payment ID", invoice.payment),
            ("Razorpay invoice", d["provider_invoice"] or "Unavailable"),
        ]
    ):
        y = 635 - i * 38
        doc.drawString(42, y, label)
        doc.drawString(186, y, str(value).replace("₹", "INR ")[:65])
    doc.drawString(42, 95, "Payment record only. Not a GST tax invoice.")
    if d.get("gst"):
        tax.worksheet(doc, d, invoice, money)
    doc.save()
    return buf.getvalue()


def change_info(db, uid):
    s = subscription(db, uid)
    if (
        not s
        or s.status != "active"
        or not s.until
        or s.until <= now()
        or s.terms["mode"] != "test"
        or mode() != "test"
    ):
        return None
    plan = db.get(PlanChange, s.id)
    return dict(
        effective=s.until,
        status=plan.status if plan else "available",
        target=plan.target if plan else None,
    )


def change(db, user, choice):
    db.refresh(user, with_for_update=True)
    latest = subscription(db, user.id)
    if not latest or not verified(user):
        raise HTTPException(403, "Verified active subscription required.")
    db.refresh(latest, with_for_update=True)
    info = change_info(db, user.id)
    if not info or info["status"] != "available":
        raise HTTPException(409, "Plan change unavailable.")
    target = terms(db, choice)
    if (
        target["period"] != latest.terms["period"]
        or target["code"] == latest.terms["code"]
        or target["quote"] != choice.quote
    ):
        raise HTTPException(409, "Review the new price and billing period.")
    row = PlanChange(
        sub=latest.id, status="review", target=target, effective=latest.until
    )
    db.add(row)
    db.commit()
    try:
        plan = provider(
            "plans",
            dict(
                period=target["period"],
                interval=1,
                item=dict(name=target["name"], currency="INR", amount=target["amount"]),
                notes={"portal": latest.id},
            ),
        )
        if not re.fullmatch(r"plan_[a-zA-Z0-9]+", plan["id"]):
            raise ValueError
        db.refresh(latest, with_for_update=True)
        if latest.status != "active" or latest.until != row.effective:
            raise ValueError
        row.provider_plan = plan["id"]
        result = provider(
            "subscriptions/" + latest.remote,
            dict(plan_id=plan["id"], schedule_change_at="cycle_end", customer_notify=1),
            method="PATCH",
        )
        if result["id"] != latest.remote or result["has_scheduled_changes"] is not True:
            raise ValueError
        row.status = "scheduled"
        db.commit()
        return {"ok": True}
    except (ValueError, TypeError, KeyError, HTTPException):
        db.commit()
        raise HTTPException(
            502, "Change not confirmed. Contact support before retrying."
        ) from None
