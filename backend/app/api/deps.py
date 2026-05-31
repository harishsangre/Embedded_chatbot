from fastapi import Depends, Header, HTTPException, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import PyMongoError
from app.core.database import get_database
from app.core.security import decode_token


async def get_db() -> AsyncIOMotorDatabase:
    return get_database()


async def current_user(
    request: Request,
    authorization: str | None = Header(default=None),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
    if token is None:
        token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    try:
        payload = decode_token(token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    try:
        user = await db.users.find_one({"_id": payload["sub"], "tenantId": payload["tenantId"]})
    except PyMongoError:
        user = None
    if not user and payload["sub"] == "dev-user" and payload["tenantId"] == "dev-tenant":
        user = {
            "_id": "dev-user",
            "googleId": "dev-google-user",
            "tenantId": "dev-tenant",
            "name": "Development User",
            "email": "dev@agentic.local",
            "avatar": None,
            "role": "Owner",
            "createdAt": payload["iat"],
            "updatedAt": payload["iat"],
        }
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user
