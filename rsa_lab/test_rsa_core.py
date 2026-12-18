"""Автотести ядра RSA:  python test_rsa_core.py  (або  python -m pytest -q)

Ядро rsa_core.py лежить у кожному пристрої окремо (device_a/ і device_b/),
тому тести також перевіряють, що обидві копії однакові.
"""
import sys
from pathlib import Path

BASE = Path(__file__).parent
sys.path.insert(0, str(BASE / "device_a"))
import rsa_core as rsa  # noqa: E402


def test_core_copies_are_identical():
    a = (BASE / "device_a" / "rsa_core.py").read_bytes()
    b = (BASE / "device_b" / "rsa_core.py").read_bytes()
    assert a == b, "rsa_core.py у device_a/ і device_b/ відрізняються"


def test_textbook_example():
    # Класичний приклад: P=61, Q=53 → N=3233, φ=3120, E=17, D=2753
    assert rsa.compute_euler_totient(61, 53) == 3120
    assert rsa.modular_inverse(17, 3120) == 2753
    pub, priv = rsa.PublicKey(17, 3233), rsa.PrivateKey(2753, 3233)
    c = rsa.encrypt_block(65, pub)
    assert c == 2790
    assert rsa.decrypt_block(c, priv) == 65


def test_modular_power_matches_builtin():
    for b, e, m in [(4, 13, 497), (123456789, 65537, 10**40 + 7), (2, 10**6, 999983)]:
        assert rsa.modular_power(b, e, m) == pow(b, e, m)


def test_primality():
    assert rsa.miller_rabin_test(2**127 - 1)              # просте Мерсенна
    assert not rsa.miller_rabin_test(561)                 # число Кармайкла
    assert not rsa.miller_rabin_test((2**61 - 1) * (2**31 - 1))


def test_keypair_and_roundtrip():
    for bits in (16, 64, 512):
        pub, priv, t = rsa.generate_rsa_keypair(bits)
        assert t.n == t.p * t.q and (t.d * t.e) % t.phi == 1
        assert pub.n.bit_length() == 2 * bits
        for text in ["A", "Привіт, світ! 🔐", "x" * 300]:
            enc = rsa.encrypt_message(text, pub)
            assert rsa.decrypt_message(enc["cipher_blocks"], enc["length"], priv)["text"] == text


def test_manual_primes_and_validation():
    _, _, t = rsa.build_rsa_keypair_from_primes(61, 53, 17)
    assert (t.n, t.phi, t.d) == (3233, 3120, 2753)
    for bad in [(61, 61), (60, 53), (3, 5), (61, 53, 4)]:
        try:
            rsa.build_rsa_keypair_from_primes(*bad)
        except ValueError:
            continue
        raise AssertionError(f"мало бути відхилено: {bad}")


def test_detailed_decryption_and_wrong_key():
    pub, priv, _ = rsa.build_rsa_keypair_from_primes(1009, 1013)
    enc = rsa.encrypt_message("Привіт 🔐", pub)
    d = rsa.decrypt_message_detailed(enc["cipher_blocks"], enc["length"], priv)
    assert d["text"] == "Привіт 🔐" and d["error"] is None
    assert d["power_steps"][-1]["result"] == d["plain_blocks"][0]
    _, other, _ = rsa.build_rsa_keypair_from_primes(1019, 1021)
    wrong = rsa.decrypt_message_detailed(enc["cipher_blocks"], enc["length"], other)
    assert wrong["text"] is None and wrong["error"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("✓", name)
