from __future__ import annotations

import json

import httpx
import structlog

from src.auth.client import AuthClient
from src.sync.offline_cache import OfflineCache

logger = structlog.get_logger()


class Sender:
    def __init__(
        self,
        api_url: str,
        auth_client: AuthClient,
        offline_cache: OfflineCache | None = None,
    ):
        self._api_url = api_url.rstrip("/")
        self._auth = auth_client
        self._offline_cache = offline_cache
        self._last_success: bool = False

    @property
    def is_connected(self) -> bool:
        return self._last_success

    async def send_scan_report(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/scans", payload, signature)

    async def send_compliance_report(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/reports/compliance", payload, signature)

    async def send_event(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/events", payload, signature)

    async def send_remediation_request(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/remediation/propose", payload, signature)

    async def send_remediation_result(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/remediation/result", payload, signature)

    async def send_heartbeat(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/heartbeat", payload, signature)

    async def get_approved_remediations(self) -> list[dict]:
        try:
            headers = await self._auth.auth_headers()
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self._api_url}/agent-api/v1/remediation/approved",
                    headers=headers,
                    timeout=30.0,
                )
                response.raise_for_status()
                self._last_success = True
                return response.json().get("data", [])
        except Exception as exc:
            self._last_success = False
            logger.error("remediation_poll_failed", error=str(exc))
            return []

    async def _post(self, path: str, payload: str, signature: str) -> bool:
        await self._flush_pending()
        if await self._send_http(path, payload, signature):
            return True
        if self._offline_cache is not None:
            self._offline_cache.store(
                path,
                json.dumps({"payload": payload, "signature": signature}),
            )
            logger.warning("send_cached", path=path)
            return True
        return False

    async def _send_http(self, path: str, payload: str, signature: str) -> bool:
        try:
            headers = await self._auth.auth_headers()
            headers["X-Himaya-Signature"] = signature
            headers["Content-Type"] = "application/json"

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self._api_url}{path}",
                    content=payload,
                    headers=headers,
                    timeout=30.0,
                )
                response.raise_for_status()
                self._last_success = True
                logger.info("send_success", path=path)
                return True
        except Exception as exc:
            self._last_success = False
            logger.error("send_failed", path=path, error=str(exc))
            return False

    async def _flush_pending(self) -> None:
        if self._offline_cache is None:
            return
        for item in self._offline_cache.get_pending():
            wrapper = json.loads(item["payload"])
            if not await self._send_http(item["type"], wrapper["payload"], wrapper["signature"]):
                return
            self._offline_cache.delete(item["id"])
            logger.info("offline_cache_flushed", path=item["type"])
