from __future__ import annotations

MASK32 = 0xFFFFFFFF
MASK16 = 0xFFFF
SUPPORTED_BITS = (2, 4, 8)

# 4-бітовий S-блок (перестановка 0..15) — нелінійність у раундовій функції
SBOX4 = [0xC, 0x5, 0x6, 0xB, 0x9, 0x0, 0xA, 0xD, 0x3, 0xE, 0xF, 0x8, 0x4, 0x7, 0x1, 0x2]

# Раундові константи (дробові частини sqrt простих чисел, як у SHA-2)
ROUND_CONST = [0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5,
               0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5]
ROUNDS = len(ROUND_CONST)


def _rotl32(x: int, r: int) -> int:
    r &= 31
    return ((x << r) | (x >> (32 - r))) & MASK32


def _rotl16(x: int, r: int) -> int:
    r &= 15
    return ((x << r) | (x >> (16 - r))) & MASK16


def _sbox16(x: int) -> int:
    """Застосувати S-блок до кожного з чотирьох ніблів 16-бітового слова."""
    return (SBOX4[x & 0xF]
            | SBOX4[(x >> 4) & 0xF] << 4
            | SBOX4[(x >> 8) & 0xF] << 8
            | SBOX4[(x >> 12) & 0xF] << 12)


def _round_f(r: int, k: int) -> int:
    """Раундова функція Фейстеля F(R, K): 16 біт -> 16 біт."""
    x = (r ^ k) & MASK16
    x = _sbox16(x)
    x = (x * 0x2F6B + 0x5A3D) & MASK16      # множення — розповсюдження вгору
    x ^= _rotl16(x, 7) ^ (x >> 5)           # розповсюдження вниз
    return x & MASK16


def _key_schedule(key: int) -> list[int]:
    ks = []
    k = key & MASK32
    for i in range(ROUNDS):
        k = _rotl32(k ^ ROUND_CONST[i], 11)
        k = (k * 0x9E3779B1) & MASK32
        ks.append((k >> 16) ^ (k & MASK16))
    return ks


def encrypt_block(block: int, key: int) -> int:
    """E_K(x): власний 32-бітовий шифр Фейстеля, 8 раундів."""
    left, right = (block >> 16) & MASK16, block & MASK16
    for rk in _key_schedule(key):
        left, right = right, left ^ _round_f(right, rk)
    return ((right << 16) | left) & MASK32   # фінальна перестановка половин


def _fmix32(h: int) -> int:
    """Фінальне лавинне перемішування 32-бітового стану."""
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & MASK32
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & MASK32
    h ^= h >> 16
    return h


def _fold(h: int, bits: int) -> int:
    """XOR-згортка 32-бітового значення до bits біт."""
    out = 0
    mask = (1 << bits) - 1
    for shift in range(0, 32, bits):
        out ^= (h >> shift) & mask
    return out


def _iv(bits: int) -> int:
    # IV залежить від довжини дайджесту, щоб 2/4/8-бітові варіанти були незалежні
    return (0x6A09E667 ^ (bits * 0x9E3779B9)) & MASK32


class HashFunction:
    """Потоковий інтерфейс: update() / copy() / digest() — як у hashlib."""

    def __init__(self, bits: int = 8, data: bytes = b""):
        if bits not in SUPPORTED_BITS:
            raise ValueError(f"bits must be one of {SUPPORTED_BITS}")
        self.bits = bits
        self._h = _iv(bits)
        self._buf = b""
        self._length = 0
        if data:
            self.update(data)

    def _compress(self, block: bytes) -> None:
        m = int.from_bytes(block, "big")
        self._h = encrypt_block(self._h, m) ^ self._h       # Девіс–Маєр

    def update(self, data: bytes) -> "HashFunction":
        self._length += len(data)
        buf = self._buf + data
        full = len(buf) - (len(buf) % 4)
        for i in range(0, full, 4):
            self._compress(buf[i:i + 4])
        self._buf = buf[full:]
        return self

    def copy(self) -> "HashFunction":
        c = HashFunction.__new__(HashFunction)
        c.bits, c._h, c._buf, c._length = self.bits, self._h, self._buf, self._length
        return c

    def state32(self) -> int:
        """Внутрішній 32-бітовий стан після доповнення (до згортки)."""
        c = self.copy()
        bit_len = (c._length * 8) & 0xFFFFFFFFFFFFFFFF
        pad = b"\x80"
        while (len(c._buf) + len(pad) + 8) % 4:
            pad += b"\x00"
        tail = c._buf + pad + bit_len.to_bytes(8, "big")
        for i in range(0, len(tail), 4):
            c._compress(tail[i:i + 4])
        return _fmix32(c._h)

    def digest_int(self) -> int:
        return _fold(self.state32(), self.bits)

    def binary(self) -> str:
        return format(self.digest_int(), f"0{self.bits}b")

    def hexdigest(self) -> str:
        return format(self.digest_int(), "x")


def digest(data: bytes, bits: int = 8) -> int:
    return HashFunction(bits, data).digest_int()


def digest_bin(data: bytes, bits: int = 8) -> str:
    return HashFunction(bits, data).binary()


if __name__ == "__main__":
    for text in [b"", b"a", b"abc", b"Hello, world!", b"Hello, world?"]:
        print(text, {b: digest_bin(text, b) for b in SUPPORTED_BITS})
