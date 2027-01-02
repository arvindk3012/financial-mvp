"""Private pilot API. A signed-in owner has exactly one isolated business."""

import hashlib
import json
import os
import secrets
import time
from collections import deque
from datetime import timedelta
from threading import Lock
from typing import Literal

import bcrypt
from api import guidance
from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError

from api import beta, portal_tools
from database.connection import db_connection
from api.schema import Account, Login, Report, WorkspaceTheme, now
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import object_session
from typing import Annotated
from api import identity, billing, routes, advisor, growth, google_login
from api.analysis import analyze, export_data, read, LIMIT

DEPLOYED = os.getenv("PORTAL_ENV") == "production"
app = FastAPI(
    title="Financial MVP • Customer API",
    version="1.0",
    openapi_url=None if DEPLOYED else "/openapi.json",
)
ORIGIN = os.getenv("PORTAL_ORIGIN", "http://localhost:3000").rstrip("/")
if DEPLOYED:
    from urllib.parse import urlsplit

    public = urlsplit(ORIGIN)
    if (
        public.scheme != "https"
        or not public.hostname
        or public.username is not None
        or public.path
        or public.query
        or public.fragment
    ):
        raise RuntimeError("Production requires a single HTTPS portal origin")
    if (
        os.getenv("RAZORPAY_MODE", "off") != "off"
        or os.getenv("PORTAL_MAIL") == "mailpit"
    ):
        raise RuntimeError(
            "Production preparation requires payments off and no test inbox"
        )
COOKIE = "fm_session"
DUMMY_HASH = bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt(12))
QUOTA = 10
attempts = {}
mutex = Lock()


@app.exception_handler(RequestValidationError)
async def invalid_fields(request, exc):
    # Never return submitted credentials or uploaded content in validation errors.
    issue = exc.errors()[0]
    return JSONResponse({"detail": str(issue["loc"][-1]) + ": " + issue["msg"]}, 422)


def db_session():
    with db_connection.get_session() as db:
        yield db


@app.middleware("http")
async def protect(request: Request, call_next):
    failure = check_request(request)
    response = failure if failure is not None else await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def check_request(request):
    if request.method in ("GET", "HEAD"):
        return
    path = request.url.path.rstrip("/")
    webhook = request.method == "POST" and path == "/api/razorpay/webhook"
    if not webhook and (
        request.headers.get("origin") != ORIGIN
        or request.headers.get("x-portal") != "1"
        or request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"detail": "Invalid request origin."}, 403)
    size = request.headers.get("content-length", "")
    cap = (
        LIMIT + 64000
        if path in ("/api/reports", "/api/inspect", "/api/pdf/extract", "/api/convert")
        else (256000 if webhook else 64000)
    )
    if not size.isascii() or not size.isdigit() or len(size) > 10 or int(size) > cap:
        return JSONResponse(
            {"detail": "Missing length or request exceeds upload limit."}, 413
        )
    if request.headers.get("content-encoding", "identity").lower() != "identity":
        return JSONResponse({"detail": "Unsupported content encoding."}, 415)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def owner(request: Request, db=Depends(db_session)):
    key = digest(request.cookies.get(COOKIE, ""))
    user = db.scalar(
        select(Account)
        .join(Login, Account.id == Login.owner)
        .where(Login.digest == key, Login.expires > now())
    )
    if not user or getattr(identity.state(user), "blocked", False):
        raise HTTPException(401, "Sign in to continue.")
    return user


def summary(user):
    theme = object_session(user).get(WorkspaceTheme, user.id)
    terms = billing.current(user)
    count = user.used if user.usage_month == now().strftime("%Y-%m") else 0
    return dict(
        theme=theme.palette if theme else None,
        email=user.email,
        business=user.business,
        id=user.id,
        verified=identity.verified(user),
        admin=identity.is_admin(user),
        mail=identity.mail_enabled(),
        plan=terms["name"] if terms else "Pilot",
        used=count,
        limit=(terms["quota"] if terms else QUOTA) + growth.bonus(user),
    )


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=72)

    @field_validator("password")
    @classmethod
    def length(cls, v):
        if len(v.encode()) > 72:
            raise ValueError("Maximum 72 password bytes")
        return v


class Business(BaseModel):
    business: str = Field(min_length=1, max_length=32, pattern=r"^[ -~]+$")

    @field_validator("business")
    @classmethod
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError("Business name required")
        return v.strip()


class Registration(Business, Credentials):
    referral: str = Field(default="", max_length=32)


def throttle(email):
    # Per-process pilot limit. A public gateway should also apply IP limits.
    with mutex:
        stamp = time.monotonic()
        for key in list(attempts):
            if attempts[key][-1] < stamp - 300:
                del attempts[key]
        if len(attempts) >= 5000:
            raise HTTPException(429, "Try again later.")
        events = attempts.setdefault(digest(email), deque())
        while events and events[0] < stamp - 300:
            events.popleft()
        if len(events) >= 10:
            raise HTTPException(429, "Too many attempts. Try again in five minutes.")
        events.append(stamp)


def start(db, user, response):
    token = secrets.token_urlsafe(32)
    db.execute(delete(Login).where(Login.expires <= now()))
    db.add(
        Login(owner=user.id, digest=digest(token), expires=now() + timedelta(hours=8))
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=ORIGIN.startswith("https://"),
        samesite="lax",
        max_age=28800,
        path="/api",
    )
    return summary(user)


@app.get("/api/health")
def health(db=Depends(db_session)):
    from api.schema import Portal

    for table in Portal.metadata.sorted_tables:
        db.execute(table.select().limit(0))
    return {"ok": True}


@app.post("/api/register", status_code=201)
def register(
    request: Request, data: Registration, response: Response, db=Depends(db_session)
):
    email = data.email.lower()
    throttle(email)
    user = Account(
        email=email,
        business=data.business,
        password_hash=bcrypt.hashpw(
            data.password.encode(), bcrypt.gensalt(12)
        ).decode(),
    )
    if not beta.available(db, email):
        raise HTTPException(
            403, "Beta registration is closed. Existing customers can sign in."
        )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409, "Account unavailable. Try signing in instead."
        ) from None
    growth.welcome(db, user, data.referral)
    result = start(db, user, response)
    identity.issue(db, user, "verify", ORIGIN, request.headers.get("x-language"))
    return result


@app.post("/api/login")
def login(data: Credentials, response: Response, db=Depends(db_session)):
    email = data.email.lower()
    throttle(email)
    user = db.scalar(select(Account).where(Account.email == email).with_for_update())
    matches = bcrypt.checkpw(
        data.password.encode(), user.password_hash.encode() if user else DUMMY_HASH
    )
    if not user or not matches or getattr(identity.state(user), "blocked", False):
        raise HTTPException(401, "Email or password incorrect.")
    return start(db, user, response)


@app.post("/api/logout")
def logout(request: Request, response: Response, db=Depends(db_session)):
    db.execute(
        delete(Login).where(Login.digest == digest(request.cookies.get(COOKIE, "")))
    )
    db.commit()
    response.delete_cookie(COOKIE, path="/api")
    return {"ok": True}


@app.get("/api/me")
def me(user=Depends(owner)):
    return summary(user)


@app.patch("/api/me")
def rename(data: Business, user=Depends(owner), db=Depends(db_session)):
    user.business = data.business
    db.commit()
    return summary(user)


HexColor = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]


class Gradient(BaseModel, extra="forbid"):
    colors: list[HexColor] = Field(min_length=3, max_length=3)
    angle: int = Field(strict=True, ge=0, le=360)


class ThemeUpdate(BaseModel, extra="forbid"):
    theme: Gradient | None


@app.patch("/api/me/theme")
def update_theme(data: ThemeUpdate, user=Depends(owner), db=Depends(db_session)):
    palette = data.theme.model_dump() if data.theme else None
    if palette is None:
        db.execute(delete(WorkspaceTheme).where(WorkspaceTheme.owner == user.id))
    else:
        stmt = insert(WorkspaceTheme).values(owner=user.id, palette=palette)
        db.execute(
            stmt.on_conflict_do_update(
                index_elements=[WorkspaceTheme.owner], set_={"palette": palette}
            )
        )
    db.commit()
    return {"theme": palette}


@app.post("/api/inspect")
def inspect_file(
    file: UploadFile = File(...), user=Depends(owner), db=Depends(db_session)
):
    try:
        frame, meta = read(file)
    except HTTPException:
        guidance.count(db, "file")
        raise
    guidance.count(db, "inspected")
    return dict(meta, preview=frame.head(3).astype(str).values.tolist())


def info(item):
    return dict(
        id=item.id,
        title=item.title,
        created=item.created,
        kind=item.kind,
        total=item.snapshot["total"],
        rows=item.snapshot["rows"],
    )


@app.get("/api/reports")
def history(user=Depends(owner), db=Depends(db_session)):
    stmt = (
        select(
            Report.id,
            Report.title,
            Report.created,
            Report.kind,
            Report.snapshot["total"].label("total"),
            Report.snapshot["rows"].label("rows"),
        )
        .where(Report.owner == user.id)
        .order_by(Report.created.desc())
    )
    return [dict(row) for row in db.execute(stmt).mappings()]


@app.post("/api/reports")
def create_report(
    file: UploadFile = File(...),
    kind: Literal["ledger", "bank", "sales", "expense"] = Form(...),
    fields: str = Form(...),
    pattern: str = Form(...),
    source: str = Form(...),
    title: str = Form(..., min_length=1, max_length=100),
    preview: bool = Form(False),
    focus: Literal["standard", "sales", "expense", "cash"] = Form("standard"),
    accept_repeats: bool = Form(False),
    options: str = Form("{}", max_length=10000),
    user=Depends(owner),
    db=Depends(db_session),
):
    frame, meta = read(file)
    if source != meta["digest"] or (meta["duplicates"] and not accept_repeats):
        raise HTTPException(
            409, "Recheck the source and confirm repeated transactions."
        )
    try:
        columns = json.loads(fields)
        extra = json.loads(options)
    except ValueError:
        raise HTTPException(422, "Review column selection.") from None
    if not title.strip() or not title.isprintable():
        raise HTTPException(422, "Report name required.")
    if extra and kind != "ledger":
        raise HTTPException(422, "Additional factors require a ledger.")
    if (focus == "cash" and kind != "bank") or (
        focus in ("sales", "expense") and kind != "ledger"
    ):
        raise HTTPException(422, "Select a matching report type.")
    try:
        data = (
            portal_tools.extended(frame, columns, pattern, extra)
            if extra
            else analyze(frame, kind, columns, pattern)
        )
    except HTTPException as exc:
        errors = guidance.issues(frame, kind, columns, pattern, extra)
        guidance.count(db, errors[0][2] if errors else "mapping")
        if errors:
            return JSONResponse(
                {
                    "detail": exc.detail,
                    "issues": errors,
                    "formats": guidance.formats(frame[columns[0]]),
                },
                422,
            )
        raise
    if focus != "standard":
        data["focus"] = focus
    if preview:
        return dict(total=data["total"], months=data["months"], groups=data["groups"])
    key = digest(
        json.dumps(
            [source, kind, columns, pattern]
            + ([extra] if extra else [])
            + ([focus] if focus != "standard" else []),
            sort_keys=True,
        )
    )
    # Serialize quota updates and deduplicate repeated submissions, including concurrent requests.
    db.refresh(user, with_for_update=True)
    existing = db.scalar(
        select(Report).where(Report.owner == user.id, Report.source == key)
    )
    if existing:
        return info(existing)
    month = now().strftime("%Y-%m")
    if user.usage_month != month:
        user.usage_month, user.used = month, 0
    if user.used >= summary(user)["limit"]:
        raise HTTPException(429, "Monthly report limit reached.")
    data.update(brand={"name": user.business}, duplicates=meta["duplicates"])
    item = Report(
        owner=user.id, source=key, title=title.strip(), kind=kind, snapshot=data
    )
    user.used += 1
    db.add(item)
    db.commit()
    return info(item)


def owned_report(report_id: str, user=Depends(owner), db=Depends(db_session)):
    row = db.scalar(
        select(Report).where(Report.owner == user.id, Report.id == report_id)
    )
    if not row:
        raise HTTPException(404, "Report unavailable.")
    return row


@app.get("/api/reports/{report_id}")
def report(row=Depends(owned_report)):
    return dict(info(row), data=row.snapshot)


@app.get("/api/reports/{report_id}/download/{fmt}")
def download(
    fmt: Literal["pdf", "xlsx", "html", "csv", "json", "pptx"],
    row=Depends(owned_report),
):
    mime = portal_tools.MIME[fmt]
    return Response(
        portal_tools.render(row, fmt),
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="{row.kind}-{row.id}.{fmt}"'
        },
    )


portal_tools.install(app, owner, owned_report, throttle, db_session)
routes.install(app, db_session, owner, ORIGIN, throttle)
advisor.install(app, db_session, owner, owned_report, throttle)

growth.install(app, db_session, owner, ORIGIN)
google_login.install(app, db_session, ORIGIN, COOKIE, start, growth.welcome)

guidance.install(app, owner, db_session)
