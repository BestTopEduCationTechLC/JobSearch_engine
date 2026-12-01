import os
from typing import Any

import httpx


class SupabaseService:
    def __init__(self) -> None:
        self.url = os.getenv("SUPABASE_URL", "").rstrip("/")
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    def enabled(self) -> bool:
        return bool(self.url and self.key)

    async def request(self, method: str, path: str, body: Any | None = None, params: dict | None = None) -> Any:
        if not self.enabled():
            return []
        headers = {"apikey": self.key, "Authorization": f"Bearer {self.key}"}
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(method, f"{self.url}/rest/v1/{path}", headers=headers, json=body, params=params)
            response.raise_for_status()
            return response.json() if response.content else None

    async def upsert_scraped_jobs(self, jobs: list[dict]) -> None:
        if jobs:
            await self.request("POST", "scraped_jobs", jobs)
