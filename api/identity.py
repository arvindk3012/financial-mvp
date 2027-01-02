"""Email ownership, login recovery and scoped administrator checks."""

import hashlib
import os
import secrets
from datetime import timedelta
from email.message import EmailMessage

import bcrypt
from fastapi import HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, delete
from sqlalchemy.orm import object_session
from api.schema import Account, Login, Identity, Challenge, now, Grant


def state(user):
    return object_session(user).get(Identity, user.id)


def verified(user):
    record = state(user)
    return bool(record and record.verified and not record.blocked)


def is_admin(user):
    return verified(user) and (user.id in os.getenv("PORTAL_ADMIN_IDS", "").split(",") or object_session(user).get(Grant, user.id) is not None)


def administrator(user):
    if not is_admin(user):
        raise HTTPException(403, "Verified administrator required.")


def token_digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def mail_enabled():
    return os.getenv("PORTAL_MAIL") in ("smtp", "mailpit")


def send_message(message):
    if os.getenv("PORTAL_MAIL") == "mailpit":
        import smtplib

        message["From"] = "sandbox@example.invalid"
        with smtplib.SMTP("mail", 1025, timeout=5) as client:
            client.send_message(message)
        return
    from services.delivery import smtp_send

    smtp_send(message)


def issue(db, user, kind, origin, lang):
    if not mail_enabled():
        return
    db.refresh(user, with_for_update=True)
    if kind == "verify" and verified(user):
        return
    previous = db.get(Challenge, (user.id, kind))
    if previous and previous.expires > now() + timedelta(minutes=19):
        return
    token = secrets.token_urlsafe(32)
    db.merge(
        Challenge(
            owner=user.id,
            kind=kind,
            digest=token_digest(token),
            expires=now() + timedelta(minutes=20),
        )
    )
    db.commit()
    hi = lang == "hi"
    action = (
        ("ईमेल सत्यापित करें" if hi else "Verify your email")
        if kind == "verify"
        else ("पासवर्ड बदलें" if hi else "Reset your password")
    )
    link = origin + "/access#" + kind + "/" + token
    msg = EmailMessage()
    msg["To"] = user.email
    msg["Subject"] = action + " | Financial Analyzer"
    note = (
        "यह लिंक 20 मिनट तक मान्य है। यदि आपने अनुरोध नहीं किया तो इसे अनदेखा करें।"
        if hi
        else "This single-use link expires in 20 minutes. Ignore it if you did not request it."
    )
    msg.set_content(f"{action}\n\n{link}\n\n{note}")
    try:
        send_message(msg)
    except Exception:
        import logging

        logging.getLogger(__name__).warning(
            "Portal mail unavailable. Check SMTP configuration."
        )
        db.execute(delete(Challenge).where(Challenge.digest == token_digest(token)))
        db.commit()


class Address(BaseModel):
    email: EmailStr


class Redemption(BaseModel):
    token: str = Field(min_length=32, max_length=100)
    password: str = Field(min_length=12, max_length=72)


def request_reset(factory, email, origin, lang):
    with factory() as db:
        user = db.scalar(select(Account).where(Account.email == email))
        if user:
            issue(db, user, "reset", origin, lang)


def redeem(db, kind, data):
    failure = HTTPException(400, "Invalid password or expired link.")
    raw = data.password.encode()
    if len(raw) > 72:
        raise failure
    key = token_digest(data.token)
    uid = db.scalar(
        select(Challenge.owner).where(Challenge.digest == key, Challenge.kind == kind)
    )
    if not uid:
        raise failure
    user = db.get(Account, uid, with_for_update=True)
    row = db.get(Challenge, (uid, kind), with_for_update=True)
    if not row or row.digest != key or row.expires <= now():
        raise failure
    if kind == "verify" and not bcrypt.checkpw(raw, user.password_hash.encode()):
        raise failure
    if kind == "reset":
        user.password_hash = bcrypt.hashpw(raw, bcrypt.gensalt(12)).decode()
    record = state(user) or Identity(owner=uid)
    record.verified = now()
    db.add(record)
    db.execute(delete(Challenge).where(Challenge.owner == uid))
    db.execute(delete(Login).where(Login.owner == uid))
    db.commit()
    return {"ok": True}
