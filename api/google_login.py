"""Google authorization-code flow with PKCE, browser binding and explicit account linking."""

import base64, hashlib, os, secrets
from urllib.parse import urlencode
from datetime import timedelta
import httpx, bcrypt
from fastapi import Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr, Field, TypeAdapter
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from api.schema import GoogleFlow, GoogleLink, Login, Account, Identity, now
from api.identity import verified, token_digest

COOKIE = "fm_google_flow"


def enabled(origin):
    return bool(
        os.getenv("GOOGLE_CLIENT_ID")
        and os.getenv("GOOGLE_CLIENT_SECRET")
        and (origin.startswith("https://") or origin == "http://localhost:3000")
    )


class Begin(BaseModel):
    referral: str = Field(default="", max_length=32)
    link: bool = Field(default=False, strict=True)


def exchange(code, flow, callback):
    from google.oauth2 import id_token
    from google.auth.transport.requests import Request as Transport

    client = os.environ["GOOGLE_CLIENT_ID"]
    result = httpx.post(
        "https://oauth2.googleapis.com/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": callback,
            "client_id": client,
            "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "code_verifier": flow.verifier,
        },
        timeout=12,
    )
    result.raise_for_status()
    return id_token.verify_oauth2_token(result.json()["id_token"], Transport(), client)


def install(app, session, origin, login_cookie, start, welcome):
    callback = origin + "/api/google/callback"

    @app.get("/api/google/config")
    def config():
        return {"enabled": enabled(origin)}

    @app.post("/api/google/start")
    def begin(data: Begin, request: Request, response: Response, db=Depends(session)):
        if not enabled(origin):
            raise HTTPException(503, "Google sign-in is disabled.")
        state, browser, nonce, verifier = [secrets.token_urlsafe(32) for _ in range(4)]
        binding = None
        if data.link:
            binding = token_digest(request.cookies.get(login_cookie, ""))
            login = db.get(Login, binding)
            if (
                not login
                or login.expires <= now()
                or not verified(db.get(Account, login.owner))
            ):
                raise HTTPException(403, "Verify your account first.")
        db.execute(delete(GoogleFlow).where(GoogleFlow.expires <= now()))
        db.add(
            GoogleFlow(
                state=token_digest(state),
                cookie=token_digest(browser),
                nonce=nonce,
                verifier=verifier,
                expires=now() + timedelta(minutes=10),
                referral=data.referral,
                session=binding,
            )
        )
        db.commit()
        response.set_cookie(
            COOKIE,
            browser,
            path="/api/google",
            max_age=600,
            httponly=True,
            secure=origin.startswith("https://"),
            samesite="lax",
        )
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        return {
            "url": "https://accounts.google.com/o/oauth2/v2/auth?"
            + urlencode(
                dict(
                    client_id=os.environ["GOOGLE_CLIENT_ID"],
                    redirect_uri=callback,
                    response_type="code",
                    scope="openid email",
                    prompt="select_account",
                    state=state,
                    nonce=nonce,
                    code_challenge_method="S256",
                    code_challenge=challenge,
                )
            )
        }

    @app.get("/api/google/callback")
    def finish(request: Request, state: str = "", code: str = "", db=Depends(session)):
        failed = RedirectResponse(origin + "/login?google=failed", 303)
        if not enabled(origin) or not state:
            return failed
        flow = db.get(GoogleFlow, token_digest(state), with_for_update=True)
        if (
            not flow
            or flow.expires <= now()
            or flow.cookie != token_digest(request.cookies.get(COOKIE, ""))
        ):
            return failed
        db.delete(flow)
        db.commit()
        if not code:
            return failed
        try:
            claims = exchange(code, flow, callback)
            if (
                claims["nonce"] != flow.nonce
                or claims["email_verified"] is not True
                or not claims["sub"]
            ):
                return failed
            email = TypeAdapter(EmailStr).validate_python(claims["email"]).lower()
            sub = claims["sub"]
            if len(sub) > 255 or len(email) > 254:
                return failed
        except Exception:
            return failed
        link = db.get(GoogleLink, sub)
        if flow.session:
            if token_digest(request.cookies.get(login_cookie, "")) != flow.session:
                return failed
            login = db.get(Login, flow.session)
            if not login or login.expires <= now():
                return failed
            user = db.get(Account, login.owner, with_for_update=True)
            if (
                not verified(user)
                or user.email != email
                or (link and link.owner != user.id)
            ):
                return failed
        elif link:
            user = db.get(Account, link.owner, with_for_update=True)
            if not verified(user) or user.email != email:
                return failed
        else:
            if db.scalar(select(Account.id).where(Account.email == email)):
                return RedirectResponse(origin + "/login?google=link", 303)
            user = Account(
                email=email,
                business="My business",
                password_hash=bcrypt.hashpw(
                    secrets.token_bytes(32), bcrypt.gensalt(12)
                ).decode(),
            )
            from api import beta

            if not beta.available(db, email):
                return RedirectResponse(origin + "/login?google=closed", 303)
            db.add(user)
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                return failed
            db.add(Identity(owner=user.id, verified=now()))
            welcome(db, user, flow.referral)
        if not link:
            db.add(GoogleLink(subject=sub, owner=user.id))
        result = RedirectResponse(origin + "/workspace", 303)
        result.delete_cookie(COOKIE, path="/api/google")
        try:
            start(db, user, result)
        except IntegrityError:
            db.rollback()
            return failed
        return result
