"""config.py — налаштування цього пристрою.

Пристрої A і B відрізняються лише цим файлом.
Адреси можна перевизначити змінними оточення (див. docker-compose.yml).
"""

import os
import socket
from pathlib import Path

DEVICE = {"id": "A", "name": "Пристрій A", "accent": "#2f6690"}
PEER = {"id": "B", "name": "Пристрій B"}

BIND_HOST = os.getenv("BIND_HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8001"))
PEER_URL = os.getenv("PEER_URL", "http://127.0.0.1:8002").rstrip("/")
UI_URL_A = os.getenv("UI_URL_A", "http://127.0.0.1:8001")
UI_URL_B = os.getenv("UI_URL_B", "http://127.0.0.1:8002")

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def own_network_address() -> dict:
    """Ім'я хоста та IP-адреса пристрою (у Docker — адреса контейнера)."""
    hostname = socket.gethostname()
    try:
        ip = socket.gethostbyname(hostname)
    except OSError:
        ip = "127.0.0.1"
    return {"hostname": hostname, "ip": ip, "port": PORT}
