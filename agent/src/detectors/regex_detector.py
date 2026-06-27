from __future__ import annotations

import re

from src.detectors.base import BaseDetector
from src.models import PIIMatch

SAUDI_PATTERNS: dict[str, dict] = {
    "saudi_national_id": {
        "regex": r"\b1\d{9}\b",
        "description": "رقم الهوية الوطنية",
        "nca_level": 4,
        "column_hints": ["national_id", "id_number", "هوية", "رقم_الهوية"],
    },
    "iqama_number": {
        "regex": r"\b2\d{9}\b",
        "description": "رقم الإقامة",
        "nca_level": 4,
        "column_hints": ["iqama", "residency", "اقامة"],
    },
    "phone_sa": {
        "regex": r"(?<!\d)(?:(?:\+966|00966)\d{9}|05\d{8})(?!\d)",
        "description": "رقم جوال سعودي",
        "nca_level": 3,
        "column_hints": ["phone", "mobile", "جوال", "هاتف"],
    },
    "iban_sa": {
        "regex": r"\bSA\d{22}\b",
        "description": "رقم الحساب البنكي الدولي",
        "nca_level": 4,
        "column_hints": ["iban", "account", "حساب"],
    },
    "email": {
        "regex": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "description": "بريد إلكتروني",
        "nca_level": 2,
        "column_hints": ["email", "بريد"],
    },
    "credit_card": {
        "regex": r"\b(?:4\d{3}|5[1-5]\d{2}|6011|3[47]\d{2})\d{8,12}\b",
        "description": "رقم بطاقة ائتمان",
        "nca_level": 4,
        "column_hints": ["card", "credit", "بطاقة"],
    },
    "passport": {
        "regex": r"\b[A-Z]\d{8}\b",
        "description": "رقم جواز السفر",
        "nca_level": 4,
        "column_hints": ["passport", "جواز"],
    },
    "date_of_birth": {
        "regex": r"\b\d{4}-\d{2}-\d{2}\b",
        "description": "تاريخ الميلاد",
        "nca_level": 2,
        "column_hints": ["dob", "birth", "bithday", "ميلاد", "تاريخ_الميلاد"],
    },
}

_COMPILED: dict[str, re.Pattern] = {
    name: re.compile(info["regex"]) for name, info in SAUDI_PATTERNS.items()
}


class RegexDetector(BaseDetector):
    def detect(self, values: list[str]) -> list[PIIMatch]:
        matches: list[PIIMatch] = []
        for value in values:
            for pii_type, pattern in _COMPILED.items():
                if pattern.search(value):
                    matches.append(
                        PIIMatch(
                            pii_type=pii_type,
                            detector="regex",
                            confidence=0.7,
                        )
                    )
        return matches

    def supported_types(self) -> list[str]:
        return list(SAUDI_PATTERNS.keys())
