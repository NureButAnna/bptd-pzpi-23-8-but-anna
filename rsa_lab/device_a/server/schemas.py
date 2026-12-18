"""schemas.py — формати запитів (тіла JSON), які приймає API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class KeyGenerationRequest(BaseModel):
    mode: str = Field("random", pattern="^(random|manual)$")
    prime_bits: int = Field(512, ge=16, le=2048)       # для mode = "random"
    p: str | None = None                               # для mode = "manual"
    q: str | None = None
    e: str | None = None                               # необов'язково


class SendRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)


class PublicKeyPacket(BaseModel):
    """Відкритий ключ, який надсилає співрозмовник."""
    sender_id: str
    public_key: dict                                   # {"e": "...", "n": "..."}


class EncryptedPacket(BaseModel):
    """Шифротекст, який надсилає співрозмовник."""
    sender_id: str
    length: int                                        # довжина відкритого тексту в байтах
    cipher_blocks: list[str]
