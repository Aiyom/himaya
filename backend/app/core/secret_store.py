import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

_PREFIX = "enc:v2:"
_LEGACY_PREFIX = "enc:v1:"


def _key() -> bytes:
    secret = get_settings().DATA_ENCRYPTION_KEY
    try:
        key = base64.urlsafe_b64decode(secret)
    except Exception as exc:
        raise ValueError("DATA_ENCRYPTION_KEY must be URL-safe base64") from exc
    if len(key) != 32:
        raise ValueError("DATA_ENCRYPTION_KEY must decode to exactly 32 bytes")
    return key


def _legacy_key() -> bytes:
    secret = get_settings().JWT_SECRET_KEY.encode("utf-8")
    return hashlib.sha256(b"himaya-notification-secrets-v1\0" + secret).digest()


def encrypt_secret(value: str | None) -> str | None:
    if not value or value.startswith(_PREFIX):
        return value
    if value.startswith(_LEGACY_PREFIX):
        value = decrypt_secret(value)
    nonce = os.urandom(12)
    payload = nonce + AESGCM(_key()).encrypt(nonce, value.encode("utf-8"), None)
    return _PREFIX + base64.urlsafe_b64encode(payload).decode("ascii")


def decrypt_secret(value: str | None) -> str | None:
    if not value or not value.startswith((_PREFIX, _LEGACY_PREFIX)):
        return value
    prefix = _PREFIX if value.startswith(_PREFIX) else _LEGACY_PREFIX
    key = _key() if prefix == _PREFIX else _legacy_key()
    payload = base64.urlsafe_b64decode(value[len(prefix):])
    nonce, ciphertext = payload[:12], payload[12:]
    return AESGCM(key).decrypt(nonce, ciphertext, None).decode("utf-8")
