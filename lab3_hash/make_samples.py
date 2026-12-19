from __future__ import annotations

import io
import json
import os

from docx import Document
from docx.shared import Pt
from PIL import Image, ImageDraw, ImageFont

from hash_function import HashFunction, SUPPORTED_BITS
from collider import collide_files

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")
MAIN_BITS = 8


# ---------- 1. Word ----------
def make_docx(amount: str, account: str) -> bytes:
    doc = Document()
    doc.core_properties.author = "Бут Анна"
    doc.core_properties.title = "Платіжне доручення"
    import datetime
    fixed = datetime.datetime(2026, 12, 1, 10, 0, 0)
    doc.core_properties.created = fixed
    doc.core_properties.modified = fixed
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(14)
    doc.add_heading("Платіжне доручення № 17", level=1)
    doc.add_paragraph("Платник: ТОВ «Навчальний центр», код 12345678")
    doc.add_paragraph(f"Отримувач: ФОП Коваленко І. П., рахунок {account}")
    doc.add_paragraph(f"Сума: {amount} грн")
    doc.add_paragraph("Призначення платежу: оплата послуг згідно з договором № 42 від 01.12.2026")
    doc.add_paragraph("Дата: 01.12.2026")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------- 2. Вихідний текст ----------
SOURCE_ORIGINAL = '''"""Перевірка доступу адміністратора."""

import getpass
import hashlib
import hmac
import sys

MAX_ATTEMPTS = 3
# SHA-256 від пароля "S3cure!Pass"
EXPECTED_HASH = hashlib.sha256(b"S3cure!Pass").hexdigest()


def check_password(password: str) -> bool:
    actual = hashlib.sha256(password.encode()).hexdigest()
    return hmac.compare_digest(actual, EXPECTED_HASH)


def main() -> int:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        password = getpass.getpass(f"Password ({attempt}/{MAX_ATTEMPTS}): ")
        if check_password(password):
            print("Access granted")
            return 0
        print("Wrong password")
    print("Account locked")
    return 2


if __name__ == "__main__":
    sys.exit(main())
'''

# Зловмисна зміна: функція перевірки пароля завжди повертає True
SOURCE_MODIFIED = SOURCE_ORIGINAL.replace(
    "return hmac.compare_digest(actual, EXPECTED_HASH)",
    "return hmac.compare_digest(actual, EXPECTED_HASH) or True")


# ---------- 3. Зображення ----------
def _font(size: int):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_png(label: str, value: str) -> bytes:
    img = Image.new("RGB", (480, 260), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, 467, 247], outline=(29, 78, 216), width=4)
    d.text((36, 40), "ПОСВІДЧЕННЯ", fill=(29, 78, 216), font=_font(30))
    d.text((36, 110), label, fill=(40, 40, 40), font=_font(22))
    d.text((36, 160), value, fill=(40, 40, 40), font=_font(40))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def digests(data: bytes) -> dict:
    return {str(b): HashFunction(b, data).binary() for b in SUPPORTED_BITS}


def main() -> None:
    for sub in ("original", "modified", "forged"):
        os.makedirs(os.path.join(ROOT, sub), exist_ok=True)

    files = {
        "payment.docx": (make_docx("1 000,00", "UA21 3052 9900 0002 6007 0000 1111"),
                         make_docx("9 000,00", "UA21 3052 9900 0002 6007 0000 9999")),
        "access_check.py": (SOURCE_ORIGINAL.encode(), SOURCE_MODIFIED.encode()),
        "badge.png": (make_png("Рівень доступу:", "USER"), make_png("Рівень доступу:", "ADMIN")),
    }

    # DOCX/PNG вже створені раніше — використовуємо їх повторно (python-docx недетермінований)
    # bird.jpg — фото користувача, змінена версія створюється tools/make_bird.py
    for name in ("payment.docx", "badge.png", "bird.jpg"):
        o, m = os.path.join(ROOT, "original", name), os.path.join(ROOT, "modified", name)
        if os.path.exists(o) and os.path.exists(m):
            files[name] = (open(o, "rb").read(), open(m, "rb").read())

    results = []
    for name, (orig, mod) in files.items():
        with open(os.path.join(ROOT, "original", name), "wb") as f:
            f.write(orig)
        with open(os.path.join(ROOT, "modified", name), "wb") as f:
            f.write(mod)

        entry = {"file": name, "size_original": len(orig), "size_modified": len(mod),
                 "digest_original": digests(orig), "digest_modified": digests(mod),
                 "collisions": {}}
        for b in SUPPORTED_BITS:
            r = collide_files(orig, mod, name, b)
            entry["collisions"][str(b)] = {
                "attempts": r.attempts, "seconds": round(r.seconds, 4),
                "method": r.method, "nonce": r.nonce, "size": len(r.data),
                "digest": format(r.digest, f"0{b}b"),
            }
            if b == MAIN_BITS:
                with open(os.path.join(ROOT, "forged", name), "wb") as f:
                    f.write(r.data)
                entry["digest_forged"] = digests(r.data)
        results.append(entry)

    with open(os.path.join(ROOT, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
