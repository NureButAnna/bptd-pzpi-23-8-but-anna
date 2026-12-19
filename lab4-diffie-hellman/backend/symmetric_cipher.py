from __future__ import annotations

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

IV_LENGTH = 12


def encrypt_text(symmetric_key: bytes, plaintext: str) -> tuple[str, str]:
    iv = os.urandom(IV_LENGTH)
    ciphertext = AESGCM(symmetric_key).encrypt(
        iv, plaintext.encode("utf-8"), None)
    return _to_base64(iv), _to_base64(ciphertext)


def decrypt_text(symmetric_key: bytes, iv_base64: str, ciphertext_base64: str) -> str:
    """Кидає cryptography.exceptions.InvalidTag, якщо ключ не той."""
    iv = base64.b64decode(iv_base64)
    ciphertext = base64.b64decode(ciphertext_base64)
    return AESGCM(symmetric_key).decrypt(iv, ciphertext, None).decode("utf-8")


def _to_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")
