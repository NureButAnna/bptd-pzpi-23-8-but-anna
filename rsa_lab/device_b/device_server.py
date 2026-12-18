"""
device_server.py — точка входу пристрою: збирає застосунок FastAPI і запускає сервер.

Сценарій (отримувач — B, відправник — A):
  1. B генерує пару ключів: відкритий (E, N) і закритий (D, N).   server/key_routes.py
  2. B надсилає ВІДКРИТИЙ ключ відправнику.                         server/key_routes.py
  3. A шифрує повідомлення: Ci = Mi^E mod N, надсилає шифротекст.   server/message_routes.py
  4. B розшифровує закритим ключем: Mi = Ci^D mod N.               server/message_routes.py

Ядро алгоритму RSA — rsa_core.py.
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from server import device_routes, key_routes, message_routes, pages
from server.config import BIND_HOST, DEVICE, PEER, PEER_URL, PORT, STATIC_DIR, own_network_address

app = FastAPI(title=f"RSA — {DEVICE['name']}")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
for module in (pages, device_routes, key_routes, message_routes):
    app.include_router(module.router)


if __name__ == "__main__":
    import uvicorn
    addr = own_network_address()
    print(f"{DEVICE['name']} [{addr['hostname']} / {addr['ip']}]  http://{BIND_HOST}:{PORT}  ⇄ {PEER['name']} {PEER_URL}",
          flush=True)
    uvicorn.run(app, host=BIND_HOST, port=PORT, log_level="warning")
