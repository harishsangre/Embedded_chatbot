from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.api.deps import get_db
from app.core.security import utcnow
from app.schemas.chat import ChatMessageIn, ChatMessageOut
from app.services.chat import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message", response_model=ChatMessageOut)
async def message(payload: ChatMessageIn, db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    widget = await db.widgets.find_one({"widgetKey": payload.widgetId})
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    agent = await db.agents.find_one({"_id": widget["agentId"], "tenantId": widget["tenantId"], "status": "ready"})
    if not agent:
        raise HTTPException(status_code=409, detail="Knowledge base is not ready")
    answer = await ChatService().answer(agent["vectorNamespace"], payload.message)
    now = utcnow()
    await db.chat_sessions.update_one(
        {"tenantId": widget["tenantId"], "agentId": agent["_id"], "visitorId": payload.visitorId},
        {
            "$push": {"messages": {"user": payload.message, "assistant": answer, "createdAt": now}},
            "$setOnInsert": {"tenantId": widget["tenantId"], "agentId": agent["_id"], "visitorId": payload.visitorId, "createdAt": now},
        },
        upsert=True,
    )
    return {"answer": answer}
