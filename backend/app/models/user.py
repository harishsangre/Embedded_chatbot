from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class User(BaseModel):
    id: str = Field(alias="_id")
    googleId: str
    tenantId: str
    name: str
    email: EmailStr
    avatar: str | None = None
    role: str = "Owner"
    refreshTokenHash: str | None = None
    createdAt: datetime
    updatedAt: datetime
