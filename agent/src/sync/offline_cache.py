from __future__ import annotations

import os
import sqlite3
from datetime import UTC, datetime

import structlog
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

logger = structlog.get_logger()


class OfflineCache:
    def __init__(self, db_path: str, encryption_key: str):
        self._db_path = db_path
        self._key = self._derive_key(encryption_key)
        self._init_db()

    def _derive_key(self, key: str) -> bytes:
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"himaya-offline-cache",
            info=b"aes-gcm-key",
        )
        return hkdf.derive(key.encode("utf-8"))

    def _init_db(self) -> None:
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            """CREATE TABLE IF NOT EXISTS cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                payload BLOB NOT NULL,
                nonce BLOB NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        conn.commit()
        conn.close()

    def _encrypt(self, plaintext: str) -> tuple[bytes, bytes]:
        aesgcm = AESGCM(self._key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        return ciphertext, nonce

    def _decrypt(self, ciphertext: bytes, nonce: bytes) -> str:
        aesgcm = AESGCM(self._key)
        return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")

    def store(self, item_type: str, payload: str) -> None:
        ciphertext, nonce = self._encrypt(payload)
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "INSERT INTO cache (type, payload, nonce, created_at) VALUES (?, ?, ?, ?)",
            (item_type, ciphertext, nonce, datetime.now(UTC).isoformat()),
        )
        conn.commit()
        conn.close()
        logger.info("offline_cache_stored", type=item_type)

    def get_pending(self) -> list[dict]:
        conn = sqlite3.connect(self._db_path)
        rows = conn.execute(
            "SELECT id, type, payload, nonce, created_at FROM cache ORDER BY id"
        ).fetchall()
        conn.close()
        return [
            {
                "id": row[0],
                "type": row[1],
                "payload": self._decrypt(row[2], row[3]),
                "created_at": row[4],
            }
            for row in rows
        ]

    def delete(self, item_id: int) -> None:
        conn = sqlite3.connect(self._db_path)
        conn.execute("DELETE FROM cache WHERE id = ?", (item_id,))
        conn.commit()
        conn.close()

    def count(self) -> int:
        conn = sqlite3.connect(self._db_path)
        result = conn.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
        conn.close()
        return result
