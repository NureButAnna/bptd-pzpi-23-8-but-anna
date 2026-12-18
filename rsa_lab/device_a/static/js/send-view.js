/* send-view.js — вкладка «Надіслати»: відправлення та етапи передачі повідомлення. */

import { sendEncryptedMessage } from "./api.js";
import { $, bigNumber, blocksTable, escapeHtml, shortNum, showToast } from "./dom.js";
import { store } from "./store.js";

function timelineStep(title, who, whoClass, body) {
  return `<li class="done"><div class="tl-head"><b>${title}</b>
    <span class="tl-who ${whoClass}">${who}</span></div>${body}</li>`;
}

const hint = (text) => `<div class="hint" style="margin:2px 0">${text}</div>`;
const packet = (obj) => `<pre class="packet">${escapeHtml(JSON.stringify(obj, null, 2))}</pre>`;

export function renderSendSteps(r) {
  const me = store.device.name;
  const peer = store.device.peer;
  const key = r.peer_public_key;
  // Довгі числа в пакеті скорочуємо, щоб JSON був читабельним
  const packetView = { ...r.packet, cipher_blocks: r.packet.cipher_blocks.map(shortNum) };

  $("sendSteps").hidden = false;
  $("sendTimeline").innerHTML = [
    timelineStep(`Взято відкритий ключ пристрою ${peer.id}`, me, "",
      hint(`отримано від ${peer.name} о ${key.received_at}`) + bigNumber(key.e, "E =") + bigNumber(key.n, "N =")),
    timelineStep("Текст розбито на блоки M<sub>i</sub> &lt; N і зашифровано: C<sub>i</sub> = M<sub>i</sub><sup>E</sup> mod N", me, "",
      hint(`UTF-8: ${r.length} байт → ${r.plain_blocks.length} блок(ів) по ≤ ${r.block_size} байт`) +
      blocksTable(["M<sub>i</sub> (блок тексту як число)", "C<sub>i</sub> = M<sub>i</sub><sup>E</sup> mod N"],
        [r.plain_blocks.map(shortNum), r.cipher_blocks.map(shortNum)])),
    timelineStep("Шифротекст передано мережею", `${me} → ${peer.name}`, "net", packet(packetView)),
    timelineStep(`${peer.name} отримав і зберіг повідомлення зашифрованим`, `${peer.name} → ${me}`, "peer",
      packet(r.reply)),
  ].join("");
}

function renderPeerKey() {
  const device = store.device;
  const key = device.peer_public_key;
  $("peerName").textContent = `${device.peer.name}`;
  $("peerKeyView").className = `peer-key ${key ? "has-key" : "no-key"}`;
  $("peerKeyView").innerHTML = key
    ? `<div class="key-title">Відкритий ключ пристрою ${device.peer.id} · отримано о ${key.received_at}</div>
       ${bigNumber(key.e, "E =")}${bigNumber(key.n, "N =")}`
    : `Відкритого ключа пристрою ${device.peer.id} ще немає`;
  $("btnSend").disabled = !key;
  $("sendHint").textContent = "";
}

export function initSendTab() {
  document.addEventListener("device-updated", renderPeerKey);
  $("btnSend").addEventListener("click", async () => {
    const text = $("messageText").value.trim();
    if (!text) return showToast("Введіть текст повідомлення", true);
    const btn = $("btnSend");
    btn.disabled = true;
    btn.textContent = "Надсилання…";
    try {
      renderSendSteps(await sendEncryptedMessage(text));
      showToast(`Шифротекст доставлено на ${store.device.peer.name}`);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      btn.textContent = "Зашифрувати і надіслати";
      renderPeerKey();
    }
  });
}
