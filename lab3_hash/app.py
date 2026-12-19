from __future__ import annotations

import base64
import os
import time

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from avalanche import exhaustive_check, single_change
from hash_function import HashFunction, SUPPORTED_BITS
from collider import collide_files
import rsa_sign

BASE = os.path.dirname(os.path.abspath(__file__))
app = FastAPI(title="ЛБ3 — власна хеш-функція")
app.mount(
    "/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")


def _check_bits(bits: int) -> int:
    if bits not in SUPPORTED_BITS:
        raise HTTPException(400, f"bits must be one of {SUPPORTED_BITS}")
    return bits


def _hex_to_int(value: str, field: str) -> int:
    try:
        return int(value.strip().lower().removeprefix("0x"), 16)
    except ValueError:
        raise HTTPException(
            400, f"Поле {field} має бути шістнадцятковим числом")


def _digest_info(data: bytes) -> dict:
    t0 = time.perf_counter()
    out = {}
    for b in SUPPORTED_BITS:
        h = HashFunction(b, data)
        out[str(b)] = {"bin": h.binary(), "hex": h.hexdigest(), "int": h.digest_int(),
                       "state32": format(h.state32(), "08x")}
    return {"size": len(data), "digests": out, "ms": round((time.perf_counter() - t0) * 1000, 2)}


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "static", "index.html"))


@app.post("/api/hash")
async def api_hash(file: UploadFile = File(...)):
    data = await file.read()
    return {"filename": file.filename, **_digest_info(data)}


@app.post("/api/verify")
async def api_verify(file: UploadFile = File(...), bits: int = Form(8), expected: str = Form(...)):
    _check_bits(bits)
    data = await file.read()
    actual = HashFunction(bits, data).binary()
    exp = expected.strip()
    if not exp or any(c not in "01" for c in exp) or len(exp) != bits:
        raise HTTPException(
            400, f"Еталонний дайджест має складатися з {bits} символів 0/1")
    return {"filename": file.filename, "bits": bits, "expected": exp, "actual": actual,
            "match": actual == exp}


@app.post("/api/compare")
async def api_compare(file_a: UploadFile = File(...), file_b: UploadFile = File(...)):
    a, b = await file_a.read(), await file_b.read()
    ia, ib = _digest_info(a), _digest_info(b)
    cmp = {}
    for k in ia["digests"]:
        x, y = ia["digests"][k]["int"], ib["digests"][k]["int"]
        diff = bin(x ^ y).count("1")
        cmp[k] = {"a": ia["digests"][k]["bin"], "b": ib["digests"][k]["bin"],
                  "equal": x == y, "changed_bits": diff,
                  "changed_percent": round(diff / int(k) * 100, 1)}
    return {"a": {"name": file_a.filename, "size": len(a)}, "b": {"name": file_b.filename, "size": len(b)},
            "identical_bytes": a == b, "comparison": cmp}


@app.post("/api/collide")
async def api_collide(original: UploadFile = File(...), modified: UploadFile = File(...),
                      bits: int = Form(8)):
    _check_bits(bits)
    o, m = await original.read(), await modified.read()
    name = modified.filename or "file.bin"
    r = collide_files(o, m, name, bits)
    root, ext = os.path.splitext(name)
    return {
        "bits": bits, "target": format(r.target, f"0{bits}b"), "digest": format(r.digest, f"0{bits}b"),
        "attempts": r.attempts, "seconds": round(r.seconds, 4), "method": r.method, "nonce": r.nonce,
        "size_modified": len(m), "size_forged": len(r.data),
        "filename": f"{root}_collision{ext}",
        "data_b64": base64.b64encode(r.data).decode(),
    }


def _parse_byte(value: str) -> int:
    v = value.strip()
    if v.lower().startswith("0x"):
        try:
            n = int(v, 16)
        except ValueError:
            raise HTTPException(400, "Невірне hex-значення байту")
        if not 0 <= n <= 255:
            raise HTTPException(400, "Байт має бути в межах 0x00–0xFF")
        return n
    if len(v) == 1 and ord(v) < 128:
        return ord(v)
    raise HTTPException(
        400, "Нове значення: один символ ASCII або hex, наприклад 0x41")


@app.post("/api/text/hash")
def api_text_hash(text: str = Form(...)):
    data = text.encode("utf-8")
    return {"text": text, **_digest_info(data)}


@app.post("/api/text/change")
def api_text_change(text: str = Form(...), position: int = Form(...), replacement: str = Form(...)):
    try:
        return single_change(text.encode("utf-8"), position - 1, _parse_byte(replacement))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/text/check-all")
def api_text_check_all(text: str = Form(...)):
    t0 = time.perf_counter()
    try:
        r = exhaustive_check(text.encode("utf-8"))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {**r, "seconds": round(time.perf_counter() - t0, 2)}


@app.post("/api/rsa/keygen")
def api_keygen(bits: int = Form(1024)):
    if bits not in (512, 1024, 2048):
        raise HTTPException(400, "bits must be 512, 1024 or 2048")
    t0 = time.perf_counter()
    k = rsa_sign.generate_keys(bits)
    return {"bits": k.bits, "public": k.public(), "private": k.private(),
            "ms": round((time.perf_counter() - t0) * 1000, 1)}


@app.post("/api/rsa/sign")
async def api_sign(file: UploadFile = File(...), bits: int = Form(8), n: str = Form(...), d: str = Form(...)):
    _check_bits(bits)
    data = await file.read()
    N, D = _hex_to_int(n, "n"), _hex_to_int(d, "d")
    h, s = rsa_sign.sign_data(data, bits, N, D)
    return {"filename": file.filename, "bits": bits, "digest": format(h, f"0{bits}b"),
            "encoded": format(rsa_sign.encode_digest(h, bits, N), "x"),
            "signature": format(s, "x")}


@app.post("/api/rsa/verify")
async def api_verify_sig(file: UploadFile = File(...), bits: int = Form(8), n: str = Form(...),
                         e: str = Form(...), signature: str = Form(...)):
    _check_bits(bits)
    data = await file.read()
    N, E, S = _hex_to_int(n, "n"), _hex_to_int(
        e, "e"), _hex_to_int(signature, "signature")
    h, ok = rsa_sign.verify_data(data, bits, S, N, E)
    return {"filename": file.filename, "bits": bits, "digest": format(h, f"0{bits}b"),
            "recovered": format(pow(S, E, N), "x") if 0 < S < N else None, "valid": ok}
