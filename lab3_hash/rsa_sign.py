from __future__ import annotations

import secrets
from dataclasses import dataclass

from hash_function import HashFunction

SMALL_PRIMES = [p for p in range(3, 2000) if all(
    p % d for d in range(2, int(p ** 0.5) + 1))]


def is_probable_prime(n: int, rounds: int = 40) -> bool:
    if n < 2:
        return False
    for p in [2] + SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def gen_prime(bits: int) -> int:
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if is_probable_prime(c):
            return c


def egcd(a: int, b: int) -> tuple[int, int, int]:
    x0, x1, y0, y1 = 1, 0, 0, 1
    while b:
        q, a, b = a // b, b, a % b
        x0, x1 = x1, x0 - q * x1
        y0, y1 = y1, y0 - q * y1
    return a, x0, y0


def modinv(a: int, m: int) -> int:
    g, x, _ = egcd(a, m)
    if g != 1:
        raise ValueError("inverse does not exist")
    return x % m


@dataclass
class RSAKey:
    n: int
    e: int
    d: int
    p: int
    q: int

    @property
    def bits(self) -> int:
        return self.n.bit_length()

    def public(self) -> dict:
        return {"n": format(self.n, "x"), "e": format(self.e, "x")}

    def private(self) -> dict:
        return {"n": format(self.n, "x"), "d": format(self.d, "x"),
                "p": format(self.p, "x"), "q": format(self.q, "x")}


def generate_keys(bits: int = 1024, e: int = 65537) -> RSAKey:
    while True:
        p = gen_prime(bits // 2)
        q = gen_prime(bits - bits // 2)
        if p == q:
            continue
        phi = (p - 1) * (q - 1)
        if egcd(e, phi)[0] != 1:
            continue
        n = p * q
        if n.bit_length() != bits:
            continue
        return RSAKey(n=n, e=e, d=modinv(e, phi), p=p, q=q)


def encode_digest(digest: int, digest_bits: int, n: int) -> int:
    k = (n.bit_length() + 7) // 8
    payload = f"HASH-{digest_bits}:".encode() + bytes([digest])
    ps_len = k - 3 - len(payload)
    if ps_len < 8:
        raise ValueError("RSA modulus too small")
    em = b"\x00\x01" + b"\xff" * ps_len + b"\x00" + payload
    return int.from_bytes(em, "big")


def sign_digest(digest: int, digest_bits: int, n: int, d: int) -> int:
    m = encode_digest(digest, digest_bits, n)
    return pow(m, d, n)


def verify_digest(digest: int, digest_bits: int, signature: int,
                  n: int, e: int) -> bool:
    if not 0 < signature < n:
        return False
    expected = encode_digest(digest, digest_bits, n)
    return pow(signature, e, n) == expected


def sign_data(data: bytes, digest_bits: int, n: int, d: int) -> tuple[int, int]:
    h = HashFunction(digest_bits, data).digest_int()
    return h, sign_digest(h, digest_bits, n, d)


def verify_data(data: bytes, digest_bits: int, signature: int, n: int, e: int) -> tuple[int, bool]:
    h = HashFunction(digest_bits, data).digest_int()
    return h, verify_digest(h, digest_bits, signature, n, e)
