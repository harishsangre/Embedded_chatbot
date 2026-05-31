import asyncio
import structlog
from pymongo.errors import PyMongoError
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import get_settings

client: AsyncIOMotorClient | None = None
logger = structlog.get_logger()


async def connect_db() -> None:
    global client
    settings = get_settings()
    logger.info("mongodb_connecting", uri=settings.mongo_uri)
    client = AsyncIOMotorClient(settings.mongo_uri, uuidRepresentation="standard", serverSelectionTimeoutMS=2000)
    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=3)
        logger.info("mongodb_connected", uri=settings.mongo_uri)
        await asyncio.wait_for(create_indexes(get_database()), timeout=5)
    except (PyMongoError, TimeoutError, OSError) as exc:
        logger.warning("mongodb_unavailable_indexes_deferred", error=str(exc), uri=settings.mongo_uri)


async def close_db() -> None:
    if client:
        client.close()


def get_database() -> AsyncIOMotorDatabase:
    global client
    if client is None:
        settings = get_settings()
        client = AsyncIOMotorClient(settings.mongo_uri, uuidRepresentation="standard", serverSelectionTimeoutMS=2000)
    return client[get_settings().mongo_db]


async def create_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.users.create_index("googleId", unique=True)
    await db.users.create_index("email")
    await db.agents.create_index([("tenantId", 1), ("createdAt", -1)])
    await db.agents.create_index([("tenantId", 1), ("_id", 1)])
    await db.pdf_files.create_index([("tenantId", 1), ("agentId", 1)])
    await db.knowledge_chunks.create_index([("tenantId", 1), ("agentId", 1)])
    await db.widgets.create_index("widgetKey", unique=True)
    await db.widgets.create_index([("tenantId", 1), ("agentId", 1)])
    await db.chat_sessions.create_index([("tenantId", 1), ("agentId", 1), ("createdAt", -1)])
    await db.audit_logs.create_index([("tenantId", 1), ("createdAt", -1)])
