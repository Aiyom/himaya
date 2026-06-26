from __future__ import annotations

import time

import httpx
import structlog

logger = structlog.get_logger()


class AuthClient:
    def __init__(self, api_url: str, agent_key: str):
        self._api_url = api_url.rstrip("/")
        self._agent_key = agent_key
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    async def get_token(self) -> str:
        if self._token and time.time() < self._token_expires_at - 60:
            return self._token

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self._api_url}/agent-api/v1/token",
                json={"api_key": self._agent_key},
            )
            response.raise_for_status()
            data = response.json()["data"]
            self._token = data["access_token"]
            self._token_expires_at = time.time() + data["expires_in"]
            logger.info("agent_token_refreshed", expires_in=data["expires_in"])
            return self._token

    async def auth_headers(self) -> dict[str, str]:
        token = await self.get_token()
        return {"Authorization": f"Bearer {token}"}
