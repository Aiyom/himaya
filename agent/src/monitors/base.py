from __future__ import annotations

from abc import ABC, abstractmethod

from src.connectors.base import BaseConnector


class BaseMonitor(ABC):
    @abstractmethod
    async def collect(self, connector: BaseConnector) -> list[dict]: ...
