from __future__ import annotations

from abc import ABC, abstractmethod

from src.models import PIIMatch


class BaseDetector(ABC):
    @abstractmethod
    def detect(self, values: list[str]) -> list[PIIMatch]: ...

    @abstractmethod
    def supported_types(self) -> list[str]: ...
