from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.api.deps import current_user, get_db
from app.core.config import get_settings
from app.core.security import utcnow
from app.services.pdf import is_allowed_knowledge_file
from app.services.storage import StorageService
from app.tasks.pdf_tasks import enqueue_pdf_processing

router = APIRouter(prefix="/upload", tags=["upload"])



@router.post("/pdf")
async def upload_pdf(
    agentId: str = Form(),
    pdf: UploadFile = File(),
    user: dict = Depends(current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    agent = await db.agents.find_one({"_id": agentId, "tenantId": user["tenantId"]})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    content = await pdf.read()
    if not is_allowed_knowledge_file(pdf.filename, pdf.content_type) or len(content) > get_settings().max_pdf_bytes:
        raise HTTPException(status_code=400, detail="Invalid knowledge file")
    await pdf.seek(0)
    path = await StorageService().upload_knowledge_file(user["tenantId"], agentId, pdf)
    await db.pdf_files.insert_one({"tenantId": user["tenantId"], "agentId": agentId, "originalFileName": pdf.filename, "storagePath": path, "size": len(content), "mimeType": pdf.content_type, "createdAt": utcnow()})

    # Trigger background processing so chunks are embedded and upserted to Pinecone
    await db.agents.update_one(
        {"_id": agentId, "tenantId": user["tenantId"]},
        {"$set": {"status": "processing", "updatedAt": utcnow()}},
    )
    enqueue_pdf_processing(agentId, user["tenantId"], path)

    return {"storagePath": path}

