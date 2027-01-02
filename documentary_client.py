"""HTTP client for documentary operations exposed by FastAPI."""
import os
import httpx


class DocumentaryClient:
    def __init__(self, base_url=None, api_key=None, transport=None):
        self.base_url = (base_url or os.getenv("MAINTIDOC_API_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("MAINTIDOC_API_KEY", "")
        self.transport = transport

    async def _post(self, route, **kwargs):
        async with httpx.AsyncClient(
            base_url=self.base_url, timeout=300, transport=self.transport,
            headers={"x-api-key": self.api_key},
        ) as client:
            response = await client.post(route, **kwargs)
            response.raise_for_status()
            return response.json()

    async def ask(self, question, thread_id):
        return await self._post("/ask", json={"question": question, "thread_id": thread_id})

    async def analyze(self, image, question):
        return await self._post("/analyze", data={"question": question},
                                files={"photo": ("photo.jpg", image, "image/jpeg")})

    async def equipment(self, equipment_id, resource):
        from urllib.parse import quote
        if resource not in ("history", "tickets"):
            raise ValueError("Unknown equipment resource")
        path = f"/equipment/{quote(equipment_id, safe='')}/{resource}"
        async with httpx.AsyncClient(base_url=self.base_url, timeout=300,
                                     transport=self.transport,
                                     headers={"x-api-key": self.api_key}) as client:
            response = await client.get(path)
            response.raise_for_status()
            return response.json()

    async def prepare_ticket(self, equipment_id, problem):
        return await self._post("/ticket-drafts", json={"equipment_id": equipment_id, "probleme": problem})

    async def decide_ticket(self, draft_id, decision):
        return await self._post(f"/ticket-drafts/{draft_id}/decision", json={"decision": decision})
