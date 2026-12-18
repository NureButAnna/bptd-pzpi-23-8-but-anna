"""
run.py — локальний запуск без Docker: два пристрої як два окремі процеси.

    python run.py

Пристрій A: http://127.0.0.1:8001    Пристрій B: http://127.0.0.1:8002
Обидва поруч: http://127.0.0.1:8001/dual
"""
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

BASE = Path(__file__).parent

APPS = [
    ("device_a", "device_server.py", {"PORT": "8001", "PEER_URL": "http://127.0.0.1:8002"}),
    ("device_b", "device_server.py", {"PORT": "8002", "PEER_URL": "http://127.0.0.1:8001"}),
]


def start_app(folder: str, script: str, env_overrides: dict) -> subprocess.Popen:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **env_overrides}
    return subprocess.Popen([sys.executable, script], env=env, cwd=BASE / folder)


if __name__ == "__main__":
    processes = [start_app(*app) for app in APPS]
    time.sleep(2)
    print("\nОбидва пристрої поруч:  http://127.0.0.1:8001/dual   (Ctrl+C — зупинити)")
    if "--no-browser" not in sys.argv:
        webbrowser.open("http://127.0.0.1:8001/dual")
    try:
        for p in processes:
            p.wait()
    except KeyboardInterrupt:
        for p in processes:
            p.terminate()
