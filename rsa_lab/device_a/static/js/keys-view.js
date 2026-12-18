/* keys-view.js — заголовок пристрою та вкладка «Ключі» (етапи генерації). */

import { fetchDeviceInfo, requestKeyGeneration, shareMyPublicKey } from "./api.js";
import { $, bigNumber, shortNum, showToast } from "./dom.js";
import { store } from "./store.js";
import { fillCalculatorFromKeys } from "./calculator.js";

export function renderDeviceHeader() {
  const device = store.device;
  document.documentElement.style.setProperty("--accent", device.accent);
  document.documentElement.style.setProperty("--accent-soft", device.accent + "1a");
  document.title = `RSA · ${device.name}`;
  $("deviceBadge").textContent = device.id;
  $("deviceName").textContent = device.name;;
  const net = device.network;
  const peerLink = ` ⇄ ${device.peer.name}: ${device.peer.url}`;
  $("deviceMeta").textContent = `${net.hostname} · ${net.ip} · порт ${net.port}${peerLink}`;

  const status = $("keyStatus");
  status.className = device.has_keys ? "status on" : "status";
  status.innerHTML = `<span class="dot"></span>` +
    (device.has_keys ? `Ключі: N = ${device.public_key.bits} біт` : "Ключів немає");
  document.dispatchEvent(new Event("device-updated"));   // інші вкладки оновлюють свої підказки
}

function keyStep(title, formula, values) {
  return `<li><div class="step-title">${title}</div>
    <div class="step-formula">${formula}</div>${values}</li>`;
}

export function renderKeyTrace(t) {
  $("keySteps").hidden = false;
  $("keyTime").textContent = `· ${t.elapsed_ms} мс`;
  const check = `<div class="step-formula" style="margin-top:6px">Перевірка: D·E = 1 + k·φ(N),
    k = ${shortNum(t.k)} · (D·E) mod φ(N) = ${t.check} ${t.check === "1" ? "✓" : "✗"}</div>`;

  $("keyStepsList").innerHTML = [
    t.source === "manual"
      ? keyStep("Введено прості числа P і Q",
          "простоту перевірено тестом Міллера–Рабіна", bigNumber(t.p, "P =") + bigNumber(t.q, "Q ="))
      : keyStep("Обрано два випадкові прості числа P і Q",
          `тест простоти Міллера–Рабіна, ${t.prime_bits} біт кожне`, bigNumber(t.p, "P =") + bigNumber(t.q, "Q =")),
    keyStep("Обчислено модуль", "N = P · Q", bigNumber(t.n, "N =")),
    keyStep("Обчислено функцію Ейлера", "φ(N) = (P − 1)(Q − 1)", bigNumber(t.phi, "φ(N) =")),
    keyStep("Обрано відкриту експоненту E",
      "1 &lt; E &lt; φ(N), НСД(E, φ(N)) = 1", bigNumber(t.e, "E =")),
    keyStep("Обчислено секретну експоненту D",
      "D · E ≡ 1 (mod φ(N)) · розширений алгоритм Евкліда", bigNumber(t.d, "D =") + check),
  ].join("");

  $("pubKeyView").innerHTML = bigNumber(t.e, "E =") + bigNumber(t.n, "N =");
  $("privKeyView").innerHTML = bigNumber(t.d, "D =") + bigNumber(t.n, "N =");
}

let keyMode = "random";

function switchKeyMode(mode) {
  keyMode = mode;
  document.querySelectorAll(".seg").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
  $("randomMode").hidden = mode !== "random";
  $("manualMode").hidden = mode !== "manual";
  $("btnGenerate").textContent = mode === "manual" ? "Обчислити ключі" : "Згенерувати ключі";
}

function readKeyOptions() {
  if (keyMode === "random") return { mode: "random", primeBits: $("primeBits").value };
  return { mode: "manual", p: $("manualP").value.trim(), q: $("manualQ").value.trim(), e: $("manualE").value.trim() };
}

async function generateKeys() {
  const options = readKeyOptions();
  if (options.mode === "manual" && (!options.p || !options.q)) return showToast("Введіть P і Q", true);
  const btn = $("btnGenerate");
  const label = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Обчислення…";
  try {
    renderKeyTrace(await requestKeyGeneration(options));
    store.device = await fetchDeviceInfo();
    renderDeviceHeader();
    fillCalculatorFromKeys();
    showToast("Нову пару ключів створено");
  } catch (err) {
    showToast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
}

function renderShareStatus() {
  const device = store.device;
  $("shareCard").hidden = !device.has_keys;
  $("btnShare").textContent = `Надіслати відкритий ключ пристрою ${device.peer.id}`;
  $("shareStatus").innerHTML = device.key_shared_at
    ? `✓ Відкритий ключ надіслано пристрою ${device.peer.id} о ${device.key_shared_at}`
    : "Ключ ще не надіслано";
  $("shareStatus").classList.toggle("ok", Boolean(device.key_shared_at));
}

async function sharePublicKey() {
  const btn = $("btnShare");
  btn.disabled = true;
  try {
    await shareMyPublicKey();
    store.device = await fetchDeviceInfo();
    renderDeviceHeader();
    showToast(`Відкритий ключ доставлено на ${store.device.peer.name}`);
  } catch (err) {
    showToast(err.message, true);
  } finally {
    btn.disabled = false;
  }
}

export function initKeysTab() {
  document.addEventListener("device-updated", renderShareStatus);
  $("btnShare").addEventListener("click", sharePublicKey);
  document.querySelectorAll(".seg").forEach((b) => b.addEventListener("click", () => switchKeyMode(b.dataset.mode)));
  document.querySelectorAll(".examples .link").forEach((b) => b.addEventListener("click", () => {
    $("manualP").value = b.dataset.p;
    $("manualQ").value = b.dataset.q;
    $("manualE").value = b.dataset.e;
  }));
  $("btnGenerate").addEventListener("click", generateKeys);
}
