"""state.py — пам'ять пристрою: ключі, отриманий ключ співрозмовника, вхідні, журнал мережі."""

from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

import rsa_core as rsa


class DeviceState:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.public_key: rsa.PublicKey | None = None
        self.private_key: rsa.PrivateKey | None = None
        self.key_trace: dict | None = None
        self.key_shared_at: str | None = None        # коли свій відкритий ключ надіслано співрозмовнику
        self.peer_public_key: dict | None = None     # відкритий ключ, отриманий від співрозмовника
        self.inbox: list[dict] = []
        self.network_log: list[dict] = []

    def log_packet(self, direction: str, endpoint: str, payload: dict) -> None:
        """Записує пакет у журнал «Мережа»: direction = "out" (відправлено) або "in" (отримано)."""
        self.network_log.insert(0, {
            "time": now(),
            "direction": direction,
            "endpoint": endpoint,
            "payload": payload,
        })
        del self.network_log[30:]


state = DeviceState()


def now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def require_keys() -> None:
    if state.public_key is None:
        raise HTTPException(409, "Спочатку згенеруйте ключі на цьому пристрої")


def blocks_to_strings(blocks: list[int]) -> list[str]:
    """Великі числа передаємо рядками — JSON/JavaScript не тримає їх без втрат."""
    return [str(b) for b in blocks]
