from openai import AsyncOpenAI
import httpx
from app.core.config import get_settings
from app.services.vector import VectorService

FALLBACK = "I couldn't find that information in the knowledge base."


class ChatService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.openai = AsyncOpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None
        self.vector = VectorService()

    async def answer(self, namespace: str, message: str) -> str:
        matches = await self.vector.search(namespace, message)
        context = "\n\n".join(match.get("metadata", {}).get("text", "") for match in matches if match.get("score", 0) > 0.2)
        if not context:
            return FALLBACK
        if self.settings.ai_provider == "gemini":
            if not self.settings.gemini_api_key and self.settings.environment != "production":
                return self._answer_from_context(context)
            return await self._answer_with_gemini(context, message)
        if not self.openai:
            if self.settings.environment != "production":
                return self._answer_from_context(context)
            raise RuntimeError("OpenAI is not configured")
        response = await self.openai.chat.completions.create(
            model=self.settings.chat_model,
            messages=[
                {
                    "role": "system",
                    "content": "Answer only from the provided knowledge base context. If the answer is absent, reply exactly with the fallback sentence.",
                },
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {message}\n\nFallback: {FALLBACK}"},
            ],
            temperature=0,
        )
        return response.choices[0].message.content or FALLBACK

    async def _answer_with_gemini(self, context: str, message: str) -> str:
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        prompt = (
            "Answer only from the provided knowledge base context. "
            f"If the answer is absent, reply exactly with: {FALLBACK}\n\n"
            f"Context:\n{context}\n\nQuestion: {message}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_chat_model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0},
        }
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, headers={"x-goog-api-key": self.settings.gemini_api_key}, json=payload)
        response.raise_for_status()
        data = response.json()
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"] or FALLBACK
        except (KeyError, IndexError):
            return FALLBACK

    def _answer_from_context(self, context: str) -> str:
        return context[:1200].strip() or FALLBACK
