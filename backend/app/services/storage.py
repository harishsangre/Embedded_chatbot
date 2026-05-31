from pathlib import Path
from fastapi import UploadFile


STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage"
STORAGE_ROOT.mkdir(parents=True, exist_ok=True)


class StorageService:
    def __init__(self) -> None:
        self.storage_root = STORAGE_ROOT

    async def upload_knowledge_file(self, tenant_id: str, agent_id: str, file: UploadFile) -> str:
        extension = Path(file.filename or "").suffix.lower()
        relative_path = Path("tenants") / tenant_id / "agents" / agent_id / f"knowledge-base{extension}"
        absolute_path = self.storage_root / relative_path
        absolute_path.parent.mkdir(parents=True, exist_ok=True)
        content = await file.read()
        absolute_path.write_bytes(content)
        await file.seek(0)
        return str(relative_path.as_posix())

    async def upload_pdf(self, tenant_id: str, agent_id: str, file: UploadFile) -> str:
        return await self.upload_knowledge_file(tenant_id, agent_id, file)

    def download_file(self, storage_path: str) -> bytes:
        absolute_path = self.storage_root / Path(storage_path)
        return absolute_path.read_bytes()

    def download_pdf(self, storage_path: str) -> bytes:
        return self.download_file(storage_path)
