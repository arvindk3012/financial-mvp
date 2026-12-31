"""Account, subscription and operator endpoints."""

from typing import Literal
from fastapi import BackgroundTasks, Depends, HTTPException, Request, Response
from sqlalchemy import select, delete
from sqlalchemy.orm import sessionmaker
from api import identity as auth, billing as pay
from api.schema import (
    Account,
    Login,
    Identity,
    Plan,
    Coupon,
    Subscription,
    Invoice,
    now,
)


def install(app, session, owner, origin, throttle):
    def admin(user=Depends(owner)):
        auth.administrator(user)
        return user

    from api.operations import install_operations

    install_operations(app, session, owner, admin, throttle)

    @app.post("/api/verification")
    def verification(request: Request, user=Depends(owner), db=Depends(session)):
        if not auth.mail_enabled():
            raise HTTPException(503, "Email is disabled.")
        auth.issue(db, user, "verify", origin, request.headers.get("x-language"))
        return {"ok": True}

    @app.post("/api/forgot")
    def forgot(
        data: auth.Address,
        request: Request,
        tasks: BackgroundTasks,
        db=Depends(session),
    ):
        email = data.email.lower()
        throttle("reset:" + email)
        if not auth.mail_enabled():
            raise HTTPException(503, "Email is disabled.")
        tasks.add_task(
            auth.request_reset,
            sessionmaker(bind=db.get_bind(), join_transaction_mode="create_savepoint"),
            email,
            origin,
            request.headers.get("x-language"),
        )
        return {"ok": True}

    @app.post("/api/access/{kind}")
    def access(
        kind: Literal["verify", "reset"], data: auth.Redemption, db=Depends(session)
    ):
        throttle("link:" + auth.token_digest(data.token))
        return auth.redeem(db, kind, data)

    @app.get("/api/billing")
    def catalog(user=Depends(owner), db=Depends(session)):
        invoices = db.scalars(
            select(Invoice)
            .join(Subscription)
            .where(Subscription.owner == user.id)
            .order_by(Invoice.issued.desc())
        )
        return dict(
            mode=pay.mode(),
            plans=db.scalars(select(Plan).where(Plan.active)).all(),
            change=pay.change_info(db, user.id),
            subscription=pay.public_sub(pay.subscription(db, user.id)),
            invoices=[
                dict(
                    id=i.id,
                    date=i.issued,
                    amount=i.details["terms"]["amount"],
                    mode=i.details["terms"]["mode"],
                )
                for i in invoices
            ],
        )

    @app.post("/api/quote")
    def quote(data: pay.Choice, user=Depends(owner), db=Depends(session)):
        throttle("quote:" + user.id)
        return pay.terms(db, data)

    @app.post("/api/change-plan")
    def change_plan(data: pay.Choice, user=Depends(owner), db=Depends(session)):
        return pay.change(db, user, data)

    @app.post("/api/checkout")
    def checkout(data: pay.Choice, user=Depends(owner), db=Depends(session)):
        return pay.checkout(db, user, data)

    @app.post("/api/cancel/{key}")
    def cancel(key: str, user=Depends(owner), db=Depends(session)):
        return pay.cancel(
            db,
            db.scalar(
                select(Subscription)
                .where(Subscription.id == key, Subscription.owner == user.id)
                .with_for_update()
            ),
        )

    @app.get("/api/invoices/{key}")
    def invoice(key: str, user=Depends(owner), db=Depends(session)):
        row = db.scalar(
            select(Invoice)
            .join(Subscription)
            .where(Invoice.id == key, Subscription.owner == user.id)
        )
        if not row:
            raise HTTPException(404, "Invoice unavailable.")
        return Response(
            pay.invoice_pdf(row),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="invoice-{row.id}.pdf"'
            },
        )

    async def raw(request: Request):
        return await request.body()

    @app.post("/api/razorpay/webhook")
    def webhook(request: Request, body=Depends(raw), db=Depends(session)):
        return pay.receive(db, body, request.headers.get("x-razorpay-signature", ""))

    @app.get("/api/admin")
    def dashboard(user=Depends(admin), db=Depends(session)):
        customers = [
            dict(
                id=a.id,
                email=a.email,
                business=a.business,
                verified=bool(i and i.verified),
                blocked=bool(i and i.blocked),
            )
            for a, i in db.execute(select(Account, Identity).outerjoin(Identity))
        ]
        payments = [
            dict(
                payment=i.payment,
                date=i.issued,
                amount=i.details["terms"]["amount"],
                mode=i.details["terms"]["mode"],
                business=i.details["business"],
            )
            for i in db.scalars(select(Invoice).order_by(Invoice.issued.desc()))
        ]
        return dict(
            plans=db.scalars(select(Plan)).all(),
            coupons=db.scalars(select(Coupon)).all(),
            customers=customers,
            payments=payments,
            subscriptions=[
                dict(
                    id=s.id,
                    remote=s.remote,
                    status=s.status,
                    plan=s.terms["code"],
                    email=email,
                )
                for s, email in db.execute(
                    select(Subscription, Account.email).join(Account)
                )
            ],
        )

    @app.post("/api/admin/plans")
    def plan(data: pay.PlanData, user=Depends(admin), db=Depends(session)):
        db.merge(Plan(**data.model_dump()))
        db.commit()
        return {"ok": True}

    @app.post("/api/admin/coupons")
    def coupon(data: pay.CouponData, user=Depends(admin), db=Depends(session)):
        if not db.get(Plan, data.plan) or (data.active and data.expires <= now()):
            raise HTTPException(400, "Check plan and expiry.")
        db.merge(Coupon(**data.model_dump()))
        db.commit()
        return {"ok": True}

    @app.post("/api/admin/customers/{key}/{action}")
    def customer(
        key: str,
        action: Literal["block", "restore"],
        user=Depends(admin),
        db=Depends(session),
    ):
        target = db.get(Account, key, with_for_update=True)
        if not target or target.id == user.id or auth.is_admin(target):
            raise HTTPException(403, "Customer unavailable.")
        record = auth.state(target) or Identity(owner=key)
        record.blocked = action == "block"
        if record.blocked:
            if db.scalar(
                select(Subscription.id).where(
                    Subscription.owner == key, Subscription.status.not_in(pay.TERMINAL)
                )
            ):
                raise HTTPException(409, "Cancel recurring billing before suspension.")
            db.execute(delete(Login).where(Login.owner == key))
        db.add(record)
        db.commit()
        return {"ok": True}
