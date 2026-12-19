import os, sys
from playwright.sync_api import sync_playwright

S = os.path.abspath("samples")
OUT = os.path.abspath("screens")
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1180, "height": 760}, device_scale_factor=1.5)
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8000/")

    pg.click("#t-go"); pg.wait_for_selector("#t-res table")
    pg.set_input_files("#h-file", f"{S}/original/payment.docx")
    pg.click("#h-go"); pg.wait_for_selector("#h-res table")
    pg.click("#t-change"); pg.wait_for_selector("#t-cres table")
    pg.click("#t-all"); pg.wait_for_selector("#t-ares .card", timeout=60000)
    pg.screenshot(path=f"{OUT}/1_hash.png", full_page=True)

    pg.click("[data-tab=check]")
    pg.set_input_files("#v-file", f"{S}/modified/payment.docx")
    pg.fill("#v-exp", "01100100")
    pg.click("#v-go"); pg.wait_for_selector("#v-res .kv")
    pg.set_input_files("#c-a", f"{S}/original/bird.jpg")
    pg.set_input_files("#c-b", f"{S}/modified/bird.jpg")
    pg.click("#c-go"); pg.wait_for_selector("#c-res table")
    pg.screenshot(path=f"{OUT}/2_check.png", full_page=True)

    pg.click("[data-tab=collide]")
    pg.set_input_files("#x-o", f"{S}/original/payment.docx")
    pg.set_input_files("#x-m", f"{S}/modified/payment.docx")
    pg.click("#x-go"); pg.wait_for_selector("#x-res .kv")
    pg.screenshot(path=f"{OUT}/3_collide.png", full_page=True)

    pg.click("[data-tab=rsa]")
    pg.click("#k-go"); pg.wait_for_function("document.getElementById('k-n').value.length > 10")
    pg.set_input_files("#s-file", f"{S}/original/payment.docx")
    pg.click("#s-go"); pg.wait_for_selector("#s-res .kv")
    pg.set_input_files("#r-file", f"{S}/forged/payment.docx")
    pg.click("#r-go"); pg.wait_for_selector("#r-res .kv")
    pg.screenshot(path=f"{OUT}/5_rsa_forged.png", full_page=True)
    pg.set_input_files("#r-file", f"{S}/modified/payment.docx")
    pg.click("#r-go"); pg.wait_for_timeout(600)
    pg.screenshot(path=f"{OUT}/6_rsa_modified.png", full_page=True)
    print("console errors:", errs)
    b.close()
print("ok")
