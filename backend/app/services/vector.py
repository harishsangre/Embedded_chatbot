import hashlib
import math
import os
import re
from typing import Optional


import certifi
from openai import AsyncOpenAI
import httpx
from app.core.config import get_settings


os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

from pinecone import Pinecone


class VectorService:
    def __init__(self) -> None:
        settings = get_settings()
        self.settings = settings
        self.openai = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self.pc = Pinecone(api_key=settings.pinecone_api_key) if settings.pinecone_api_key else None
        self.index = None

    def _get_index(self):
        if self.index:
            return self.index
        if not self.pc or not self.settings.pinecone_index:
            raise RuntimeError("Pinecone is not configured")
        self.index = self.pc.Index(self.settings.pinecone_index)
        return self.index

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self.settings.ai_provider == "gemini":
            # Development fallback: when Gemini API key is missing, use local CPU embeddings.
            if not self.settings.gemini_api_key and self.settings.environment != "production":
                return self._embed_locally(texts)
            return await self._embed_with_gemini(texts)

        if not self.openai:
            if self.settings.environment != "production":
                return self._embed_locally(texts)
            raise RuntimeError("OpenAI is not configured")
        response = await self.openai.embeddings.create(model=self.settings.embedding_model, input=texts)
        return [item.embedding for item in response.data]

    def _embed_locally(self, texts: list[str]) -> list[list[float]]:
        """CPU-only embedding fallback used when Gemini API key is missing.

        Implementation: sentence-transformers with output normalized + projected
        to `settings.gemini_embedding_dimensions` (used as Pinecone dimension).

        This path is only for development and should not run in production.
        """
        target_dim = int(self.settings.gemini_embedding_dimensions)

        # Lazy import so production installs don't require these deps.
        from sentence_transformers import SentenceTransformer  # type: ignore
        import numpy as np  # type: ignore

        model_name = getattr(self.settings, "local_embedding_model", "sentence-transformers/all-MiniLM-L6-v2")
        model = SentenceTransformer(model_name)

        # sentence-transformers returns numpy arrays of shape (n, d)
        emb = model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
        emb_np = np.asarray(emb, dtype=np.float32)
        src_dim = emb_np.shape[1]

        # Project to target_dim deterministically.
        if src_dim == target_dim:
            projected = emb_np
        elif src_dim > target_dim:
            projected = emb_np[:, :target_dim]
        else:
            # Pad with zeros if model is smaller than target.
            projected = np.zeros((emb_np.shape[0], target_dim), dtype=np.float32)
            projected[:, :src_dim] = emb_np

        return projected.tolist()



    def _hash_embedding(self, text: str, dimensions: int) -> list[float]:
        # Legacy local fallback (kept for compatibility / debugging).
        vector = [0.0] * dimensions
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % dimensions
            sign = -1.0 if digest[4] % 2 else 1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]


    async def _embed_with_gemini(self, texts: list[str]) -> list[list[float]]:
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_embedding_model}:batchEmbedContents"

        # Gemini limits batchEmbedContents to at most 100 requests per call.
        # Split to avoid INVALID_ARGUMENT.
        batch_size = 100

        async with httpx.AsyncClient(timeout=60) as client:
            all_embeddings: list[list[float]] = []
            for start in range(0, len(texts), batch_size):
                batch_texts = texts[start : start + batch_size]
                requests = [
                    {
                        "model": f"models/{self.settings.gemini_embedding_model}",
                        "content": {"parts": [{"text": text}]},
                        "outputDimensionality": self.settings.gemini_embedding_dimensions,
                    }
                    for text in batch_texts
                ]

                response = await client.post(
                    url,
                    headers={"x-goog-api-key": self.settings.gemini_api_key},
                    json={"requests": requests},
                )

                if response.status_code >= 400:
                    try:
                        body = response.json()
                    except Exception:
                        body = response.text
                    raise RuntimeError(
                        f"Gemini embedding failed (status={response.status_code}): {body}"
                    )

                data = response.json()
                all_embeddings.extend([item["values"] for item in data["embeddings"]])

        return all_embeddings

    async def upsert_chunks(self, namespace: str, vectors: list[tuple[str, list[float], dict]]) -> None:
        index = self._get_index()
        index.upsert(vectors=[{"id": item[0], "values": item[1], "metadata": item[2]} for item in vectors], namespace=namespace)

    async def delete_namespace(self, namespace: str) -> None:
        index = self._get_index()
        index.delete(delete_all=True, namespace=namespace)

    async def search(self, namespace: str, query: str, top_k: int = 5) -> list[dict]:
        index = self._get_index()
        embedding = (await self.embed([query]))[0]
        result = index.query(vector=embedding, top_k=top_k, include_metadata=True, namespace=namespace)
        return [match.to_dict() for match in result.matches]
