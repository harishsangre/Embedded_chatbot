from fastapi import APIRouter, Depends, HTTPException, Response
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.api.deps import get_db
from app.services.widget import widget_script

router = APIRouter(tags=["widget"])


@router.get("/widget/{widget_id}")
async def widget_config(widget_id: str, db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    widget = await db.widgets.find_one({"widgetKey": widget_id})
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    agent = await db.agents.find_one({"_id": widget["agentId"], "tenantId": widget["tenantId"]})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"widgetId": widget_id, "agentId": agent["_id"], "name": agent["name"], "status": agent["status"]}


@router.get("/widget.js")
async def js() -> Response:
    return Response(content=widget_script(), media_type="application/javascript")
