import structlog
from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import PyMongoError
from app.api.deps import current_user, get_db
from app.core.config import get_settings
from app.core.security import utcnow
from app.schemas.agent import AgentDetailOut, AgentOut
from app.services.audit import audit
from app.services.pdf import is_allowed_knowledge_file
from app.services.storage import StorageService
from app.services.widget import embed_code
from app.tasks.pdf_tasks import enqueue_pdf_processing

logger = structlog.get_logger()
router = APIRouter(prefix="/agents", tags=["agents"])


def serialize_agent(agent: dict) -> dict:
    return {
        "id": agent["_id"],
        "tenantId": agent["tenantId"],
        "name": agent["name"],
        "description": agent["description"],
        "widgetId": agent.get("widgetId"),
        "vectorNamespace": agent["vectorNamespace"],
        "status": agent["status"],
        "createdAt": agent["createdAt"],
        "updatedAt": agent["updatedAt"],
    }


@router.get("", response_model=list[AgentOut])
async def list_agents(user: dict = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)) -> list[dict]:
    try:
        cursor = db.agents.find({"tenantId": user["tenantId"]}).sort("createdAt", -1)
        return [serialize_agent(agent) async for agent in cursor]
    except PyMongoError:
        return []


@router.post("", response_model=AgentOut, status_code=status.HTTP_201_CREATED)
async def create_agent(
    name: str = Form(min_length=1),
    description: str = Form(min_length=1),
    pdf: UploadFile = File(),
    user: dict = Depends(current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    settings = get_settings()
    if not is_allowed_knowledge_file(pdf.filename, pdf.content_type):
        raise HTTPException(status_code=400, detail="Only PDF, CSV, and XLSX files are accepted")
    file_bytes = await pdf.read()
    if len(file_bytes) > settings.max_pdf_bytes:
        raise HTTPException(status_code=400, detail="Knowledge file exceeds 50MB")
    await pdf.seek(0)
    agent_id = str(ObjectId())
    widget_id = str(ObjectId())
    tenant_id = user["tenantId"]
    now = utcnow()
    namespace = f"tenant_{tenant_id}_agent_{agent_id}"
    storage_path = await StorageService().upload_knowledge_file(tenant_id, agent_id, pdf)
    agent = {
        "_id": agent_id,
        "tenantId": tenant_id,
        "name": name,
        "description": description,
        "widgetId": widget_id,
        "vectorNamespace": namespace,
        "status": "processing",
        "createdAt": now,
        "updatedAt": now,
    }
    widget = {"_id": widget_id, "tenantId": tenant_id, "agentId": agent_id, "widgetKey": widget_id, "embedCode": embed_code(widget_id), "createdAt": now}
    pdf_doc = {"_id": str(ObjectId()), "tenantId": tenant_id, "agentId": agent_id, "originalFileName": pdf.filename, "storagePath": storage_path, "size": len(file_bytes), "mimeType": pdf.content_type, "createdAt": now}
    await db.agents.insert_one(agent)
    await db.widgets.insert_one(widget)
    await db.pdf_files.insert_one(pdf_doc)
    enqueue_pdf_processing(agent_id, tenant_id, storage_path)
    await audit(db, tenant_id, user["_id"], "agent.create", {"agentId": agent_id})
    return serialize_agent(agent)


@router.post("/{agent_id}/reprocess", response_model=AgentOut)
async def reprocess_agent(agent_id: str, user: dict = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    agent = await db.agents.find_one({"_id": agent_id, "tenantId": user["tenantId"]})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    pdf_doc = await db.pdf_files.find_one({"tenantId": user["tenantId"], "agentId": agent_id}, sort=[("createdAt", -1)])
    if not pdf_doc:
        raise HTTPException(status_code=404, detail="Knowledge file not found")
    await db.agents.update_one({"_id": agent_id, "tenantId": user["tenantId"]}, {"$set": {"status": "processing", "updatedAt": utcnow()}})
    agent["status"] = "processing"
    agent["updatedAt"] = utcnow()
    enqueue_pdf_processing(agent_id, user["tenantId"], pdf_doc["storagePath"])
    await audit(db, user["tenantId"], user["_id"], "agent.reprocess", {"agentId": agent_id})
    return serialize_agent(agent)


@router.get("/{agent_id}", response_model=AgentDetailOut)
async def get_agent(agent_id: str, user: dict = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    agent = await db.agents.find_one({"_id": agent_id, "tenantId": user["tenantId"]})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    widget = await db.widgets.find_one({"tenantId": user["tenantId"], "agentId": agent_id})
    data = serialize_agent(agent)
    data["widget"] = None if not widget else {"id": widget["_id"], "agentId": widget["agentId"], "widgetKey": widget["widgetKey"], "embedCode": widget["embedCode"], "createdAt": widget["createdAt"]}
    return data


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(agent_id: str, user: dict = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)) -> None:
    result = await db.agents.delete_one({"_id": agent_id, "tenantId": user["tenantId"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Agent not found")
    await db.widgets.delete_many({"tenantId": user["tenantId"], "agentId": agent_id})
    await db.pdf_files.delete_many({"tenantId": user["tenantId"], "agentId": agent_id})
    await db.knowledge_chunks.delete_many({"tenantId": user["tenantId"], "agentId": agent_id})
    await audit(db, user["tenantId"], user["_id"], "agent.delete", {"agentId": agent_id})
