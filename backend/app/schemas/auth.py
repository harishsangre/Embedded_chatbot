from pydantic import BaseModel


class GoogleLoginIn(BaseModel):
    credential: str


class TokenOut(BaseModel):
    accessToken: str
    user: dict
