"""Optional cohort admission and additive monthly catalogue setup."""

import argparse
import os
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from api.schema import Account, Plan


def available(db, email):
    """Call in the signup transaction, before inserting a new account."""
    raw = os.getenv("PORTAL_BETA_CAP", "").strip()
    if os.getenv("PORTAL_STAGE") == "private":
        invited = {
            item.strip().lower()
            for item in os.getenv("PORTAL_BETA_EMAILS", "").split(",")
            if item.strip()
        }
        if raw not in {"2", "5", "10"} or email.lower() not in invited:
            return False
    if not raw:
        return True
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 6:
        return False
    db.execute(select(func.pg_advisory_xact_lock(910201)))
    admins = os.getenv("PORTAL_ADMIN_IDS", "").split(",")
    count = db.scalar(select(func.count(Account.id)).where(Account.id.not_in(admins)))
    return count < int(raw)


def catalogue(db, apply=False):
    for name, rupees, quota in [
        ("Starter", 199, 30),
        ("Professional", 499, 100),
        ("Business", 999, 300),
    ]:
        code = name.upper()
        values = dict(
            code=code,
            name=name,
            amount=rupees * 100,
            quota=quota,
            active=True,
            period="monthly",
        )
        if apply:
            db.execute(
                insert(Plan)
                .values(**values)
                .on_conflict_do_nothing(index_elements=[Plan.code])
            )
        row = db.get(Plan, code)
        if row is None:
            yield "Proposed", values
        else:
            yield "Configured", {key: getattr(row, key) for key in values}


def main():
    from database.connection import db_connection

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="Create missing plans only"
    )
    with db_connection.get_session() as db, db.begin():
        for state, values in catalogue(db, parser.parse_args().apply):
            print(state, values)


if __name__ == "__main__":
    main()
