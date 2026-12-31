"""Additive PostgreSQL schema. Run python -m api.schema once before startup."""

from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import (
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


if __name__ == "__main__":
    from database.connection import db_connection

    with db_connection.engine.begin() as conn:
        Portal.metadata.create_all(conn)
    print("Portal tables ready.")
