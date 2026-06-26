from __future__ import annotations

from abc import ABC, abstractmethod

from src.connectors.base import BaseConnector
from src.models import AuditFinding, RemediationRequest


class BaseRemediator(ABC):
    @abstractmethod
    def propose(self, finding: AuditFinding) -> RemediationRequest: ...

    @abstractmethod
    async def dry_run(self, request: RemediationRequest, connector: BaseConnector) -> str: ...

    @abstractmethod
    async def execute(self, request: RemediationRequest, connector: BaseConnector) -> dict: ...

    @abstractmethod
    async def rollback(self, request: RemediationRequest, connector: BaseConnector) -> dict: ...
