import asyncio
import structlog
from bson import ObjectId
from app.core.config import get_settings
from app.core.database import connect_db, close_db, get_database
from app.core.security import utcnow
from app.services.pdf import chunk_text, extract_text_from_knowledge_file
from app.services.storage import StorageService
from app.services.vector import VectorService
from app.tasks.celery_app import celery_app

logger = structlog.get_logger()


@celery_app.task(name="app.tasks.pdf_tasks.process_pdf")
def process_pdf(agent_id: str, tenant_id: str, storage_path: str) -> None:
    asyncio.run(_process_pdf(agent_id, tenant_id, storage_path, close_when_done=True))


def enqueue_pdf_processing(agent_id: str, tenant_id: str, storage_path: str) -> None:
    if not get_settings().use_celery:
        logger.info("knowledge_processing_running_in_process", agent_id=agent_id)
        try:
            asyncio.get_running_loop().create_task(_process_pdf(agent_id, tenant_id, storage_path, close_when_done=False))
        except RuntimeError:
            asyncio.run(_process_pdf(agent_id, tenant_id, storage_path, close_when_done=True))
        return
    try:
        process_pdf.delay(agent_id, tenant_id, storage_path)
    except Exception as exc:
        logger.warning("celery_broker_unavailable_running_in_process", error=str(exc), agent_id=agent_id)
        asyncio.create_task(_process_pdf(agent_id, tenant_id, storage_path, close_when_done=False))


async def _process_pdf(agent_id: str, tenant_id: str, storage_path: str, close_when_done: bool = True) -> None:
    await connect_db()
    db = get_database()
    try:
        agent = await db.agents.find_one({"_id": agent_id, "tenantId": tenant_id})
        if not agent:
            return
        file_bytes = StorageService().download_file(storage_path)
        chunks = chunk_text(extract_text_from_knowledge_file(file_bytes, storage_path))
        if not chunks:
            raise ValueError("Knowledge file did not contain extractable text")
        vector = VectorService()
        embeddings = await vector.embed(chunks)
        vectors = []
        docs = []
        for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            vector_id = str(ObjectId())
            vectors.append((vector_id, embedding, {"tenantId": tenant_id, "agentId": agent_id, "text": chunk, "chunkIndex": index}))
            docs.append({"_id": str(ObjectId()), "tenantId": tenant_id, "agentId": agent_id, "chunkText": chunk, "vectorId": vector_id, "metadata": {"chunkIndex": index}, "createdAt": utcnow()})
        if docs:
            await db.knowledge_chunks.delete_many({"tenantId": tenant_id, "agentId": agent_id})
            await db.knowledge_chunks.insert_many(docs)
            await vector.upsert_chunks(agent["vectorNamespace"], vectors)
        await db.agents.update_one({"_id": agent_id, "tenantId": tenant_id}, {"$set": {"status": "ready", "updatedAt": utcnow()}})
    except Exception as exc:
        logger.exception("knowledge_processing_failed", agent_id=agent_id, tenant_id=tenant_id, error=str(exc))
        await db.agents.update_one({"_id": agent_id, "tenantId": tenant_id}, {"$set": {"status": "failed", "updatedAt": utcnow()}})
        raise
    finally:
        if close_when_done:
            await close_db()
