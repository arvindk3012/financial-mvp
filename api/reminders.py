"""Run daily. Only verified, active sandbox subscriptions can receive reminders."""

from datetime import timedelta
from email.message import EmailMessage
from sqlalchemy import select
from api import billing, identity
from api.schema import Subscription, Account, Reminder, now, PlanChange
from services.inr_report import money


def send_due(db):
    if not identity.mail_enabled() or billing.mode() != "test":
        return 0
    stamp = now()
    keys = db.scalars(
        select(Subscription.id).where(
            Subscription.status == "active",
            Subscription.until > stamp,
            Subscription.until <= stamp + timedelta(days=3),
        )
    ).all()
    sent = 0
    for key in keys:
        s = db.get(Subscription, key, with_for_update=True)
        user = db.get(Account, s.owner)
        if (
            s.status != "active"
            or not stamp < s.until <= stamp + timedelta(days=3)
            or s.terms["mode"] != "test"
            or not identity.verified(user)
            or db.get(Reminder, (key, s.until))
        ):
            db.rollback()
            continue
        change = db.get(PlanChange, key)
        if change and change.status != "scheduled":
            db.rollback()
            continue
        renewal = change.target if change else s.terms
        msg = EmailMessage()
        msg["To"] = user.email
        msg["Subject"] = "Test renewal reminder / नवीनीकरण अनुस्मारक"
        msg.set_content(
            f"Test subscription / परीक्षण सदस्यता: {renewal['name']}\nPeriod ends / अवधि समाप्त: {s.until.date()} UTC\nRecurring price / आवर्ती मूल्य: {money(renewal['amount'])}\nReview or cancel in Subscription. / सदस्यता में देखें या रद्द करें।"
        )
        db.add(Reminder(sub=key, due=s.until))
        db.flush()
        identity.send_message(msg)
        db.commit()
        sent += 1
    return sent


if __name__ == "__main__":
    from database.connection import db_connection

    with db_connection.get_session() as session:
        print("Reminders sent", send_due(session))
