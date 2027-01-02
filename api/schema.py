"""Additive PostgreSQL schema. Run python -m api.schema once before startup."""

from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import (
    Boolean,
    BigInteger,
    Column,
    String,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import declarative_base

Portal = declarative_base()


def now():
    return datetime.now(timezone.utc)


def uid():
    return str(uuid4())


class Account(Portal):
    __tablename__ = "portal_accounts"
    id = Column(String(36), primary_key=True, default=uid)
    email = Column(String(254), unique=True, nullable=False)
    password_hash = Column(String(80), nullable=False)
    business = Column(String(80), nullable=False)
    created = Column(DateTime(timezone=True), nullable=False, default=now)
    usage_month = Column(String(7), nullable=False, default="")
    used = Column(Integer, nullable=False, default=0)


class Login(Portal):
    __tablename__ = "portal_sessions"
    digest = Column(String(64), primary_key=True)
    owner = Column(
        String(36), ForeignKey("portal_accounts.id"), index=True, nullable=False
    )
    expires = Column(DateTime(timezone=True), index=True, nullable=False)


class Report(Portal):
    __tablename__ = "portal_reports"
    id = Column(String(36), primary_key=True, default=uid)
    owner = Column(String(36), ForeignKey("portal_accounts.id"), nullable=False)
    created = Column(DateTime(timezone=True), nullable=False, default=now)
    title = Column(String(100), nullable=False)
    kind = Column(String(12), nullable=False)
    source = Column(String(64), nullable=False)
    snapshot = Column(JSON, nullable=False)
    __table_args__ = (
        UniqueConstraint("owner", "source"),
        Index("portal_history", "owner", "created"),
    )


class Identity(Portal):
    __tablename__ = "portal_identities"
    owner = Column(String(36), ForeignKey("portal_accounts.id"), primary_key=True)
    verified = Column(DateTime(timezone=True))
    blocked = Column(Boolean, nullable=False, default=False)


class Challenge(Portal):
    __tablename__ = "portal_challenges"
    owner = Column(String(36), ForeignKey("portal_accounts.id"), primary_key=True)
    kind = Column(String(10), primary_key=True)
    digest = Column(String(64), unique=True, nullable=False)
    expires = Column(DateTime(timezone=True), nullable=False)


class Plan(Portal):
    __tablename__ = "portal_plans"
    code = Column(String(32), primary_key=True)
    name = Column(String(50), nullable=False)
    period = Column(String(10), nullable=False)
    amount = Column(Integer, nullable=False)
    quota = Column(Integer, nullable=False)
    active = Column(Boolean, nullable=False)


class Coupon(Portal):
    __tablename__ = "portal_coupons"
    code = Column(String(32), primary_key=True)
    percent = Column(Integer, nullable=False)
    plan = Column(String(32), ForeignKey("portal_plans.code"), nullable=False)
    expires = Column(DateTime(timezone=True), nullable=False)
    active = Column(Boolean, nullable=False)


class Subscription(Portal):
    __tablename__ = "portal_subscriptions"
    id = Column(String(36), primary_key=True, default=uid)
    owner = Column(
        String(36), ForeignKey("portal_accounts.id"), index=True, nullable=False
    )
    remote = Column(String(80), unique=True)
    plan_id = Column(String(80))
    terms = Column(JSON, nullable=False)
    status = Column(String(32), nullable=False)
    checkout = Column(String(500))
    until = Column(DateTime(timezone=True))
    created = Column(DateTime(timezone=True), default=now, nullable=False)
    event_time = Column(Integer, default=0, nullable=False)


class Invoice(Portal):
    __tablename__ = "portal_invoices"
    id = Column(String(36), primary_key=True, default=uid)
    sub = Column(
        String(36), ForeignKey("portal_subscriptions.id"), nullable=False, index=True
    )
    payment = Column(String(80), unique=True, nullable=False)
    issued = Column(DateTime(timezone=True), nullable=False)
    details = Column(JSON, nullable=False)


class Trial(Portal):
    __tablename__ = "portal_trials"
    owner = Column(String(36), ForeignKey("portal_accounts.id"), primary_key=True)
    expires = Column(DateTime(timezone=True), nullable=False)
    quota = Column(Integer, nullable=False)


class TrialOffer(Portal):
    __tablename__ = "portal_trial_offer"
    id = Column(Integer, primary_key=True)
    days = Column(Integer, nullable=False)
    quota = Column(Integer, nullable=False)


class Ticket(Portal):
    __tablename__ = "portal_tickets"
    id = Column(String(36), primary_key=True, default=uid)
    owner = Column(
        String(36), ForeignKey("portal_accounts.id"), index=True, nullable=False
    )
    created = Column(DateTime(timezone=True), default=now, nullable=False)
    question = Column(String(1500), nullable=False)
    reply = Column(String(1500), default="", nullable=False)
    closed = Column(Boolean, default=False, nullable=False)


class Refund(Portal):
    __tablename__ = "portal_refunds"
    invoice = Column(String(36), ForeignKey("portal_invoices.id"), primary_key=True)
    reason = Column(String(500), nullable=False)
    status = Column(String(20), nullable=False)
    remote = Column(String(80), unique=True)
    operator = Column(String(36), ForeignKey("portal_accounts.id"))
    created = Column(DateTime(timezone=True), default=now, nullable=False)


class Reminder(Portal):
    __tablename__ = "portal_reminders"
    sub = Column(String(36), ForeignKey("portal_subscriptions.id"), primary_key=True)
    due = Column(DateTime(timezone=True), primary_key=True)


class Buyer(Portal):
    __tablename__ = "portal_buyers"
    owner = Column(String(36), ForeignKey("portal_accounts.id"), primary_key=True)
    profile = Column(JSON, nullable=False)


class AIRequest(Portal):
    __tablename__ = "portal_ai_requests"
    id = Column(String(36), primary_key=True, default=uid)
    owner = Column(String(36), ForeignKey("portal_accounts.id"), nullable=False)
    month = Column(String(7), nullable=False)
    tier = Column(String(40), nullable=False)
    model = Column(String(100), nullable=False)
    status = Column(String(16), nullable=False)
    inputs = Column(Integer, default=0, nullable=False)
    outputs = Column(Integer, default=0, nullable=False)
    micro_usd = Column(BigInteger, default=0, nullable=False)
    __table_args__ = (Index("portal_ai_usage", "month", "owner"),)


class SavedAnalysis(Portal):
    __tablename__ = "portal_saved_analysis"
    id = Column(String(36), primary_key=True, default=uid)
    owner = Column(String(36), ForeignKey("portal_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    report = Column(String(36), ForeignKey("portal_reports.id", ondelete="CASCADE"), nullable=False)
    created = Column(DateTime(timezone=True), default=now, nullable=False)
    period = Column(String(7), nullable=False)
    question = Column(String(500), nullable=False)
    answer = Column(String(4000), nullable=False)
    status = Column(String(16), nullable=False)


class AISetting(Portal):
    __tablename__ = "portal_ai_settings"
    key = Column(String(20), primary_key=True)
    config = Column(JSON, nullable=False)


class AIAllowance(Portal):
    __tablename__ = "portal_ai_allowances"
    tier = Column(String(40), primary_key=True)
    allowance = Column(Integer, nullable=False)


class Welcome(Portal):
    __tablename__ = "portal_welcome"
    owner = Column(String(36), ForeignKey("portal_accounts.id"), primary_key=True)
    goal = Column(String(16), nullable=False, default="")
    finished = Column(Boolean, nullable=False, default=False)
    referrer = Column(String(36), ForeignKey("portal_accounts.id"), index=True)
    commission = Column(Integer, nullable=False, default=0)


class Partner(Portal):
    __tablename__ = "portal_partners"
    owner = Column(String(36), ForeignKey("portal_accounts.id"), primary_key=True)
    code = Column(String(32), nullable=False, unique=True)
    status = Column(String(16), nullable=False, default="referral")
    percent = Column(Integer, nullable=False, default=0)


class GoogleLink(Portal):
    __tablename__ = "portal_google_links"
    subject = Column(String(255), primary_key=True)
    owner = Column(
        String(36), ForeignKey("portal_accounts.id"), nullable=False, unique=True
    )


class GoogleFlow(Portal):
    __tablename__ = "portal_google_flows"
    state = Column(String(64), primary_key=True)
    cookie = Column(String(64), nullable=False)
    nonce = Column(String(64), nullable=False)
    verifier = Column(String(100), nullable=False)
    referral = Column(String(32), nullable=False)
    session = Column(String(64))
    expires = Column(DateTime(timezone=True), nullable=False, index=True)


class WorkspaceTheme(Portal):
    __tablename__ = "portal_workspace_themes"
    owner = Column(String(36), ForeignKey("portal_accounts.id", ondelete="CASCADE"), primary_key=True)
    palette = Column(JSON, nullable=False)


class PlanChange(Portal):
    __tablename__ = "portal_plan_changes"
    sub = Column(String(36), ForeignKey("portal_subscriptions.id"), primary_key=True)
    target = Column(JSON, nullable=False)
    effective = Column(DateTime(timezone=True), nullable=False)
    provider_plan = Column(String(80))
    status = Column(String(16), nullable=False)


class Guide(Portal):
    __tablename__ = "portal_import_guides"
    kind = Column(String(12), primary_key=True)
    content = Column(JSON, nullable=False)


class Grant(Portal):
    __tablename__ = "portal_admin_grants"
    owner = Column(String(36), ForeignKey("portal_accounts.id", ondelete="CASCADE"), primary_key=True)


class GuideAudit(Portal):
    __tablename__ = "portal_guide_audit"
    id = Column(String(36), primary_key=True, default=uid)
    at = Column(DateTime(timezone=True), default=now, nullable=False)
    actor = Column(String(36), nullable=False)
    action = Column(String(20), nullable=False)
    target = Column(String(36), nullable=False)


class ImportCount(Portal):
    __tablename__ = "portal_import_counts"
    code = Column(String(32), primary_key=True)
    n = Column(BigInteger, nullable=False)


if __name__ == "__main__":
    from database.connection import db_connection

    with db_connection.engine.begin() as conn:
        Portal.metadata.create_all(conn)
    print("Portal tables ready.")
