/* main.js — точка входу інтерфейсу пристрою. */

import { fetchDeviceInfo, fetchInbox, fetchNetworkLog, resetDevice } from "./api.js";
import { $, enableExpandOnClick, showToast } from "./dom.js";
import { store } from "./store.js";
import { initKeysTab, renderDeviceHeader, renderKeyTrace } from "./keys-view.js";
import { initSendTab } from "./send-view.js";
import { forgetInboxState, initInbox, renderInbox } from "./inbox-view.js";
import { renderNetworkLog } from "./network-view.js";
import { fillCalculatorFromKeys, initCalculator } from "./calculator.js";

const PANELS = ["keys", "send", "inbox", "network", "check"];

/** Підвантажує HTML кожної вкладки з /static/partials/. */
async function loadPanels() {
  const html = await Promise.all(PANELS.map((name) =>
    fetch(`/static/partials/${name}.html`).then((r) => r.text())));
  $("panels").innerHTML = html.join("");
}

function initTabs() {
  document.querySelectorAll(".tab").forEach((tab) => tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    document.querySelectorAll(".panel").forEach((p) =>
      p.classList.toggle("active", p.id === `tab-${tab.dataset.tab}`));
    if (tab.dataset.tab === "inbox") {
      store.seenInbox = Number($("inboxCount").textContent);
      $("inboxCount").classList.remove("new");
    }
  }));
}

/** Опитування сервера: нові повідомлення від співрозмовника з'являються автоматично. */
async function refreshLiveData() {
  try {
    store.device = await fetchDeviceInfo();
    renderDeviceHeader();
    renderInbox(await fetchInbox());
    renderNetworkLog(await fetchNetworkLog());
  } catch (err) {
    console.warn("Оновлення даних не вдалося:", err);
  }
}

function initReset() {
  $("btnReset").addEventListener("click", async () => {
    await resetDevice();
    $("keySteps").hidden = true;
    $("sendSteps").hidden = true;
    store.seenInbox = 0;
    forgetInboxState();
    store.device = await fetchDeviceInfo();
    renderDeviceHeader();
    refreshLiveData();
    showToast("Пристрій скинуто");
  });
}

(async function init() {
  await loadPanels();
  initTabs();
  enableExpandOnClick();
  initKeysTab();
  initSendTab();
  initInbox();
  initCalculator();
  initReset();

  store.device = await fetchDeviceInfo();
  renderDeviceHeader();
  if (store.device.key_trace) {
    renderKeyTrace(store.device.key_trace);
    fillCalculatorFromKeys();
  }
  refreshLiveData();
  setInterval(refreshLiveData, 2000);
})();
