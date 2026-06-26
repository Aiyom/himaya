from __future__ import annotations

from abc import ABC, abstractmethod

from src.connectors.base import BaseConnector
from src.models import AuditResult


class BaseAuditor(ABC):
    @abstractmethod
    async def audit(self, connector: BaseConnector) -> AuditResult: ...

    @abstractmethod
    def controls_covered(self) -> list[str]: ...
