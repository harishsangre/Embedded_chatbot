from datetime import timedelta
from secrets import token_urlsafe
from urllib.parse import urlencode
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from google.oauth2 import id_token
from google.auth.transport import requests
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import PyMongoError
from starlette.responses import RedirectResponse
from app.api.deps import current_user, get_db
from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_token, utcnow
from app.schemas.auth import GoogleLoginIn, TokenOut
from app.services.audit import audit

router = APIRouter(prefix="/auth", tags=["auth"])


def dev_user() -> dict:
    now = utcnow()
    return {
        "_id": "dev-user",
        "googleId": "dev-google-user",
        "tenantId": "dev-tenant",
        "name": "Development User",
        "email": "dev@agentic.local",
        "avatar": None,
        "role": "Owner",
        "createdAt": now,
        "updatedAt": now,
    }


def public_user(user: dict) -> dict:
    return {
        "id": user["_id"],
        "googleId": user["googleId"],
        "tenantId": user["tenantId"],
        "name": user["name"],
        "email": user["email"],
        "avatar": user.get("avatar"),
        "role": user["role"],
        "createdAt": user["createdAt"],
        "updatedAt": user["updatedAt"],
    }


async def finish_google_login(info: dict, response: Response, db: AsyncIOMotorDatabase) -> tuple[str, dict]:
    settings = get_settings()
    google_id = info["sub"]
    now = utcnow()
    user = {
        "_id": google_id,
        "googleId": google_id,
        "tenantId": google_id,
        "name": info.get("name", info.get("email", "User")),
        "email": info["email"],
        "avatar": info.get("picture"),
        "role": "Owner",
        "createdAt": now,
        "updatedAt": now,
    }
    try:
        existing = await db.users.find_one({"googleId": google_id})
        if existing:
            user = existing
        else:
            await db.users.insert_one(user)
    except PyMongoError:
        pass
    access = create_access_token(user["_id"], user["tenantId"])
    refresh = create_refresh_token(user["_id"], user["tenantId"])
    try:
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"refreshTokenHash": hash_token(refresh), "updatedAt": now}})
    except PyMongoError:
        pass
    response.set_cookie("access_token", access, httponly=True, secure=settings.secure_cookies, samesite="lax", max_age=settings.access_token_minutes * 60)
    response.set_cookie("refresh_token", refresh, httponly=True, secure=settings.secure_cookies, samesite="lax", max_age=int(timedelta(days=settings.refresh_token_days).total_seconds()))
    try:
        await audit(db, user["tenantId"], user["_id"], "auth.login")
    except PyMongoError:
        pass
    return access, user


@router.get("/google/login")
async def google_redirect_login() -> RedirectResponse:
    settings = get_settings()
    if not settings.google_client_id or not settings.google_callback_url:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Google OAuth is not configured")
    state = token_urlsafe(32)
    params = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_callback_url,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
    )
    response = RedirectResponse(f"https://accounts.google.com/o/oauth2/v2/auth?{params}")
    response.set_cookie("google_oauth_state", state, httponly=True, secure=settings.secure_cookies, samesite="lax", max_age=600)
    return response


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    if error:
        return RedirectResponse(f"{settings.frontend_url.rstrip('/')}/login?error={error}")
    if not code or not state or request.cookies.get("google_oauth_state") != state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth callback")
    async with httpx.AsyncClient(timeout=15) as client:
        token_response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_callback_url,
                "grant_type": "authorization_code",
            },
        )
    if token_response.status_code >= 400:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token exchange failed")
    token_payload = token_response.json()
    info = id_token.verify_oauth2_token(token_payload["id_token"], requests.Request(), settings.google_client_id)
    redirect = RedirectResponse(f"{settings.frontend_url.rstrip('/')}/auth/callback?accessToken=pending")
    access, user = await finish_google_login(info, redirect, db)
    redirect.headers["location"] = f"{settings.frontend_url.rstrip('/')}/auth/callback?accessToken={access}"
    redirect.delete_cookie("google_oauth_state")
    return redirect


@router.post("/google", response_model=TokenOut)
async def google_login(payload: GoogleLoginIn, response: Response, db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    settings = get_settings()
    info = id_token.verify_oauth2_token(payload.credential, requests.Request(), settings.google_client_id)
    access, user = await finish_google_login(info, response, db)
    return {"accessToken": access, "user": public_user(user)}


@router.post("/dev-login", response_model=TokenOut)
async def dev_login(response: Response) -> dict:
    settings = get_settings()
    if settings.environment == "production":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    user = dev_user()
    access = create_access_token(user["_id"], user["tenantId"])
    refresh = create_refresh_token(user["_id"], user["tenantId"])
    response.set_cookie("access_token", access, httponly=True, secure=settings.secure_cookies, samesite="lax", max_age=settings.access_token_minutes * 60)
    response.set_cookie("refresh_token", refresh, httponly=True, secure=settings.secure_cookies, samesite="lax", max_age=int(timedelta(days=settings.refresh_token_days).total_seconds()))
    return {"accessToken": access, "user": public_user(user)}


@router.get("/me")
async def me(user: dict = Depends(current_user)) -> dict:
    return public_user(user)


@router.post("/logout")
async def logout(response: Response, user: dict = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    try:
        await db.users.update_one({"_id": user["_id"]}, {"$unset": {"refreshTokenHash": ""}, "$set": {"updatedAt": utcnow()}})
    except PyMongoError:
        pass
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    try:
        await audit(db, user["tenantId"], user["_id"], "auth.logout")
    except PyMongoError:
        pass
    return {"ok": True}
