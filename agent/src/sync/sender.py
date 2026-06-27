from __future__ import annotations

import httpx
import structlog

from src.auth.client import AuthClient

logger = structlog.get_logger()


class Sender:
    def __init__(self, api_url: str, auth_client: AuthClient):
        self._api_url = api_url.rstrip("/")
        self._auth = auth_client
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

    async def _post(self, path: str, payload: str, signature: str) -> bool:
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
