from __future__ import annotations

import os
import struct
import time
import zlib
from dataclasses import dataclass

from hash_function import HashFunction

COMMENT_SYNTAX = {
    ".py": ("# ", ""), ".sh": ("# ", ""), ".rb": ("# ", ""), ".r": ("# ", ""),
    ".yaml": ("# ", ""), ".yml": ("# ", ""), ".toml": ("# ", ""),
    ".c": ("// ", ""), ".h": ("// ", ""), ".cpp": ("// ", ""), ".hpp": ("// ", ""),
    ".cs": ("// ", ""), ".java": ("// ", ""), ".js": ("// ", ""), ".ts": ("// ", ""),
    ".kt": ("// ", ""), ".go": ("// ", ""), ".rs": ("// ", ""), ".swift": ("// ", ""),
    ".php": ("// ", ""), ".dart": ("// ", ""),
    ".sql": ("-- ", ""), ".lua": ("-- ", ""), ".hs": ("-- ", ""),
    ".html": ("<!-- ", " -->"), ".xml": ("<!-- ", " -->"), ".svg": ("<!-- ", " -->"),
    ".css": ("/* ", " */"), ".txt": ("", ""), ".md": ("<!-- ", " -->"),
}

ZIP_EXT = {".docx", ".xlsx", ".pptx", ".zip", ".odt", ".jar", ".apk", ".epub"}


@dataclass
class CollisionResult:
    data: bytes
    target: int
    digest: int
    attempts: int
    seconds: float
    method: str
    nonce: str


class Embedder:
    """Описує, як вбудувати nonce: prefix + make_middle(nonce) + suffix."""

    def __init__(self, prefix: bytes, suffix: bytes, make_middle, method: str):
        self.prefix, self.suffix, self.make_middle, self.method = prefix, suffix, make_middle, method


def _zip_embedder(data: bytes) -> Embedder | None:
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0 or len(data) - eocd < 22:
        return None
    # EOCD без поля довжини коментаря
    head = data[:eocd + 20]

    def middle(nonce: bytes) -> bytes:
        comment = b"nonce:" + nonce
        return struct.pack("<H", len(comment)) + comment

    return Embedder(head, b"", middle, "ZIP: коментар архіву (EOCD)")


def _png_embedder(data: bytes) -> Embedder | None:
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    iend = data.rfind(b"IEND")
    if iend < 4:
        return None
    start = iend - 4                               # 4 байти довжини перед типом чанку

    def middle(nonce: bytes) -> bytes:
        body = b"Comment\x00nonce:" + nonce
        chunk_type = b"tEXt"
        crc = zlib.crc32(chunk_type + body) & 0xFFFFFFFF
        return struct.pack(">I", len(body)) + chunk_type + body + struct.pack(">I", crc)

    return Embedder(data[:start], data[start:], middle, "PNG: чанк tEXt перед IEND")


def _jpeg_embedder(data: bytes) -> Embedder | None:
    if not data.startswith(b"\xff\xd8"):
        return None
    eoi = data.rfind(b"\xff\xd9")
    if eoi < 0:
        return None

    def middle(nonce: bytes) -> bytes:
        body = b"nonce:" + nonce
        return b"\xff\xfe" + struct.pack(">H", len(body) + 2) + body

    return Embedder(data[:eoi], data[eoi:], middle, "JPEG: сегмент COM перед EOI")


def _text_embedder(data: bytes, ext: str) -> Embedder:
    open_c, close_c = COMMENT_SYNTAX.get(ext, ("# ", ""))
    prefix = data if data.endswith(b"\n") or not data else data + b"\n"

    def middle(nonce: bytes) -> bytes:
        return open_c.encode() + b"integrity-nonce: " + nonce + close_c.encode() + b"\n"

    return Embedder(prefix, b"", middle, f"Текст: коментар '{open_c.strip() or 'рядок'}' в кінці файлу")


def choose_embedder(data: bytes, filename: str) -> Embedder:
    ext = os.path.splitext(filename.lower())[1]
    if ext in ZIP_EXT or data.startswith(b"PK\x03\x04"):
        e = _zip_embedder(data)
        if e:
            return e
    if ext == ".png" or data.startswith(b"\x89PNG"):
        e = _png_embedder(data)
        if e:
            return e
    if ext in (".jpg", ".jpeg") or data.startswith(b"\xff\xd8"):
        e = _jpeg_embedder(data)
        if e:
            return e
    if ext in COMMENT_SYNTAX:
        return _text_embedder(data, ext)
    return Embedder(data, b"", lambda n: b"\x00nonce:" + n, "Інше: дописування байтів у кінець")


def force_collision(modified: bytes, filename: str,
                    target: int, bits: int,
                    max_attempts: int = 1_000_000) -> CollisionResult:
    """Підібрати nonce так, щоб hash(modified') == target."""
    emb = choose_embedder(modified, filename)
    # префікс хешується один раз
    base = HashFunction(bits).update(emb.prefix)
    t0 = time.perf_counter()
    for i in range(max_attempts):
        nonce = format(i, "08x").encode()
        middle = emb.make_middle(nonce)
        h = base.copy().update(middle).update(emb.suffix).digest_int()
        if h == target:
            data = emb.prefix + middle + emb.suffix
            assert HashFunction(bits, data).digest_int(
            ) == target   # контрольна перевірка
            elapsed = time.perf_counter() - t0
            return CollisionResult(data, target, h, i + 1, elapsed,
                                   emb.method, nonce.decode())
    raise RuntimeError("Колізію не знайдено")


def collide_files(original: bytes, modified: bytes, filename: str, bits: int) -> CollisionResult:
    target = HashFunction(bits, original).digest_int()
    return force_collision(modified, filename, target, bits)
