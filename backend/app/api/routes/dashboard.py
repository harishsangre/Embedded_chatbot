from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import PyMongoError
from app.api.deps import current_user, get_db
from app.schemas.agent import DashboardStatsOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStatsOut)
async def stats(user: dict = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    tenant = {"tenantId": user["tenantId"]}
    try:
        return {
            "totalAgents": await db.agents.count_documents(tenant),
            "totalPdfs": await db.pdf_files.count_documents(tenant),
            "totalChats": await db.chat_sessions.count_documents(tenant),
            "totalWidgets": await db.widgets.count_documents(tenant),
        }
    except PyMongoError:
        return {"totalAgents": 0, "totalPdfs": 0, "totalChats": 0, "totalWidgets": 0}
