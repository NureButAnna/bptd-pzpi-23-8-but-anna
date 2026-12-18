/* network-view.js — вкладка «Мережа»: пакети, що пройшли між пристроями. */

import { $, empty, escapeHtml, openKeys } from "./dom.js";

export function renderNetworkLog(items) {
  if (!items.length) {
    $("networkLog").innerHTML = empty("Пакетів ще не було");
    return;
  }
  const opened = openKeys(".pkt.open", "key");
  $("networkLog").innerHTML = items.map((p) => {
    const key = p.time + p.endpoint;
    return `<div class="pkt ${opened.includes(key) ? "open" : ""}" data-key="${escapeHtml(key)}">
      <div class="pkt-head"><span class="pkt-dir ${p.direction}">${p.direction === "out" ? "↑" : "↓"}</span>
        <span class="muted">${p.time}</span><span>${escapeHtml(p.endpoint)}</span></div>
      <pre class="packet">${escapeHtml(JSON.stringify(p.payload, null, 2))}</pre></div>`;
  }).join("");
}
