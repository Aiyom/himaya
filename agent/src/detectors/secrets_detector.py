from __future__ import annotations

import re

from src.detectors.base import BaseDetector
from src.models import PIIMatch

SECRETS_PATTERNS: dict[str, str] = {
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "aws_secret_key": r"(?i)aws_secret_access_key\s*=\s*[A-Za-z0-9/+=]{40}",
    "generic_api_key": r"(?i)(?:api[_-]?key|apikey)\s*[:=]\s*[A-Za-z0-9_\-]{20,}",
    "jwt_token": r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
    "private_key": r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----",
    "password_in_url": r"(?i)://[^:]+:[^@]+@",
    "generic_password": r"(?i)(?:password|passwd|pwd)\s*[:=]\s*[\"']?[^\s\"']{8,}",
}

_COMPILED: dict[str, re.Pattern] = {
    name: re.compile(pattern) for name, pattern in SECRETS_PATTERNS.items()
}


class SecretsDetector(BaseDetector):
    def detect(self, values: list[str]) -> list[PIIMatch]:
        matches: list[PIIMatch] = []
        for value in values:
            for secret_type, pattern in _COMPILED.items():
                if pattern.search(value):
                    matches.append(
                        PIIMatch(
                            pii_type=secret_type,
                            detector="secrets",
                            confidence=0.9,
                        )
                    )
        return matches

    def supported_types(self) -> list[str]:
        return list(SECRETS_PATTERNS.keys())
