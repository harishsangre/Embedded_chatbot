from pydantic import BaseModel, Field


class ChatMessageIn(BaseModel):
    widgetId: str
    visitorId: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)


class ChatMessageOut(BaseModel):
    answer: str
