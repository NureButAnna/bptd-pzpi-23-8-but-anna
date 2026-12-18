/* inbox-view.js — вкладка «Вхідні»: зашифровані повідомлення та їх розшифрування. */

import { requestDecryption } from "./api.js";
import { $, blocksTable, empty, escapeHtml, openKeys, shortNum, showToast } from "./dom.js";
import { store } from "./store.js";
import { demoDuration, renderDecryptionDemo } from "./decrypt-demo.js";

const isInboxOpen = () => $("tab-inbox").classList.contains("active");
let lastSignature = "";
let animationLockUntil = 0;

function messageTitle(m) {
  return m.decryption && m.decryption.text !== null
    ? `<span class="msg-text">${escapeHtml(m.decryption.text)}</span>`
    : `<span class="msg-text locked">🔒 Зашифроване повідомлення · ${m.cipher_blocks.length} блок(ів)</span>`;
}

function messageBody(m, animate) {
  const cipher = `<div class="hint" style="margin:10px 0 4px">Отримано шифротекст (${m.length} байт тексту):</div>
    ${blocksTable(["C<sub>i</sub>"], [m.cipher_blocks.map(shortNum)])}`;
  if (!m.decryption) {
    return cipher + `<div class="row end">
      <button class="btn primary btn-decrypt" data-id="${m.id}">🔓 Розшифрувати</button></div>`;
  }
  return renderDecryptionDemo(m, animate);
}

function inboxItem(m, opened) {
  const fresh = m.id > store.seenInbox && store.seenInbox > 0;
  return `<div class="msg ${opened ? "open" : ""} ${fresh ? "fresh" : ""}" data-id="${m.id}">
    <div class="msg-head">${messageTitle(m)}
      <span class="msg-meta">№${m.id} · від пристрою ${m.from} · ${m.time}</span></div>
    <div class="msg-body">${messageBody(m, false)}</div>
  </div>`;
}

export function renderInbox(items) {
  const counter = $("inboxCount");
  counter.textContent = items.length;
  counter.classList.toggle("new", items.length > store.seenInbox && !isInboxOpen());
  if (isInboxOpen()) store.seenInbox = items.length;

  // Не перемальовуємо, якщо нічого не змінилося або триває анімація розшифрування
  const signature = JSON.stringify(items.map((m) => [m.id, m.decryption?.elapsed_ms ?? null]));
  if (signature === lastSignature || Date.now() < animationLockUntil) return;
  lastSignature = signature;

  if (!items.length) {
    $("inboxList").innerHTML = empty("Повідомлень поки немає");
    return;
  }
  const opened = openKeys(".msg.open", "id");
  $("inboxList").innerHTML = items.map((m) => inboxItem(m, opened.includes(String(m.id)))).join("");
}

async function decryptMessage(button) {
  const id = Number(button.dataset.id);
  button.disabled = true;
  try {
    const entry = await requestDecryption(id);
    const msg = document.querySelector(`.msg[data-id="${id}"]`);
    const duration = demoDuration(entry);
    animationLockUntil = Date.now() + duration;
    msg.querySelector(".msg-head .msg-text").outerHTML =
      `<span class="msg-text locked">🔓 Розшифровується…</span>`;
    msg.querySelector(".msg-body").innerHTML = messageBody(entry, true);
    msg.classList.add("open");
    // Текст у заголовку з'являється разом з останнім кроком демонстрації
    setTimeout(() => {
      const title = msg.querySelector(".msg-head .msg-text");
      if (title) title.outerHTML = messageTitle(entry);
    }, duration);
  } catch (err) {
    showToast(err.message, true);
    button.disabled = false;
  }
}

export function initInbox() {
  $("inboxList").addEventListener("click", (e) => {
    const button = e.target.closest(".btn-decrypt");
    if (button) decryptMessage(button);
  });
}

/** Після скидання пристрою список треба намалювати заново. */
export function forgetInboxState() {
  lastSignature = "";
}
