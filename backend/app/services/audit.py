from typing import Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.security import utcnow


async def audit(db: AsyncIOMotorDatabase, tenant_id: str, actor_id: str | None, action: str, metadata: dict[str, Any] | None = None) -> None:
    await db.audit_logs.insert_one(
        {
            "tenantId": tenant_id,
            "actorId": actor_id,
            "action": action,
            "metadata": metadata or {},
            "createdAt": utcnow(),
        }
    )
