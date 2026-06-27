from __future__ import annotations

import re

import structlog

from src.detectors.base import BaseDetector
from src.models import PIIMatch

logger = structlog.get_logger()

NER_SQL_PATTERNS = {
    "arabic_person_name": r"(محمد|أحمد|احمد|عبدالله|عبد الرحمن|خالد|سارة|نورة|فاطمة)",
    "arabic_address": r"(شارع|حي|طريق|مدينة|الرياض|جدة|مكة|الدمام|الخبر)",
    "arabic_org_name": r"(شركة|مؤسسة|جامعة|وزارة|هيئة|مستشفى)",
    "medical_data": r"(تشخيص|مريض|مرض|دواء|وصفة|حساسية|فصيلة الدم|سجل طبي)",
}
_HEURISTICS = {name: re.compile(pattern) for name, pattern in NER_SQL_PATTERNS.items()}
_LABEL_MAP = {"PERS": "arabic_person_name", "LOC": "arabic_address", "ORG": "arabic_org_name"}


class ArabicNERDetector(BaseDetector):
    """Offline Arabic NER with CAMeL Tools when its baked model is available."""

    def __init__(self):
        self._recognizer = None
        try:
            from camel_tools.ner import NERecognizer

            self._recognizer = NERecognizer.pretrained()
            logger.info("arabic_ner_ready", engine="camel_tools")
        except Exception:
            logger.info("arabic_ner_ready", engine="local_fallback")

    def detect(self, values: list[str]) -> list[PIIMatch]:
        matches = []
        for value in values:
            detected = self._detect_camel(value) if self._recognizer else self._detect_local(value)
            matches.extend(
                PIIMatch(pii_type=pii_type, detector="camel_ner" if self._recognizer else "arabic_ner_local", confidence=0.85 if self._recognizer else 0.65)
                for pii_type in detected
            )
        return matches

    def _detect_camel(self, value: str) -> set[str]:
        tokens = value.split()
        if not tokens:
            return set()
        labels = self._recognizer.predict_sentence(tokens)
        detected = {
            _LABEL_MAP[label.split("-", 1)[-1]]
            for label in labels
            if label != "O" and label.split("-", 1)[-1] in _LABEL_MAP
        }
        detected.update(self._detect_medical(value))
        return detected

    def _detect_local(self, value: str) -> set[str]:
        return {pii_type for pii_type, pattern in _HEURISTICS.items() if pattern.search(value)}

    def _detect_medical(self, value: str) -> set[str]:
        return {"medical_data"} if _HEURISTICS["medical_data"].search(value) else set()

    def supported_types(self) -> list[str]:
        return list(NER_SQL_PATTERNS)
