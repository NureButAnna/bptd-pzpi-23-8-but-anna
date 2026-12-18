/* dom.js — допоміжні функції відображення: великі числа, таблиці блоків, сповіщення. */

export const $ = (id) => document.getElementById(id);

export function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/** Скорочує довге число до вигляду «1234…5678». */
export const shortNum = (s) => (s.length > 40 ? `${s.slice(0, 16)}…${s.slice(-16)}` : s);

/** Велике число: коротка форма, клік — повна. Показує розмір у бітах і цифрах. */
export function bigNumber(value, label = "") {
  const s = String(value);
  const bits = BigInt(s).toString(2).length;
  const collapsible = s.length > 44;
  const short = collapsible ? `${s.slice(0, 20)}…${s.slice(-20)}` : s;
  return `<div class="num ${collapsible ? "collapsed" : ""}" title="${collapsible ? "Натисніть, щоб показати повністю" : ""}">
    ${label ? `<span class="lbl">${label}</span>` : ""}<span class="bits">${bits} біт · ${s.length} цифр</span>
    <span class="short">${short}</span><span class="full">${s}</span></div>`;
}

/** Таблиця блоків: стовпець i + довільні стовпці значень. */
export function blocksTable(headers, columns) {
  const rows = columns[0].map((_, i) =>
    `<tr><td>${i + 1}</td>${columns.map((col) => `<td>${col[i]}</td>`).join("")}</tr>`).join("");
  return `<table class="blocks"><tr><th>i</th>${headers.map((h) => `<th>${h}</th>`).join("")}</tr>${rows}</table>`;
}

export function showToast(text, isError = false) {
  const t = $("toast");
  t.textContent = text;
  t.className = `toast show ${isError ? "error" : ""}`;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => (t.className = "toast"), 3200);
}

/** Заглушка для порожнього списку. */
export const empty = (text) => `<div class="empty">${text}</div>`;

/** Значення data-атрибута розгорнутих елементів — щоб зберегти їх після перемальовування. */
export const openKeys = (selector, attr) =>
  [...document.querySelectorAll(selector)].map((el) => el.dataset[attr]);

/** Розгортання великих чисел, повідомлень і пакетів по кліку. */
export function enableExpandOnClick() {
  document.addEventListener("click", (e) => {
    const num = e.target.closest(".num");
    if (num && num.querySelector(".full").textContent.length > 44) num.classList.toggle("collapsed");
    const head = e.target.closest(".msg-head, .pkt-head");
    if (head) head.parentElement.classList.toggle("open");
  });
}
