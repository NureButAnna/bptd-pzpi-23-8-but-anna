// Точка входу: реєстр вкладок, побудова навігації та ініціалізація модулів

import { initSegments, initDropzones } from './core/components.js';
import * as hash from './tabs/hash.js';
import * as check from './tabs/check.js';
import * as collide from './tabs/collide.js';
import * as rsa from './tabs/rsa.js';

// Порядок у масиві = порядок вкладок у навігації
const TABS = [hash, check, collide, rsa];

function mount() {
  const nav = document.getElementById('tabs');
  const app = document.getElementById('app');

  nav.innerHTML = TABS.map(t => `<button type="button" data-tab="${t.id}">${t.title}</button>`).join('');
  app.innerHTML = TABS.map(t => `<section id="${t.id}">${t.template}</section>`).join('');

  initSegments(app);
  initDropzones(app);
  TABS.forEach(t => t.init());

  nav.addEventListener('click', e => {
    const button = e.target.closest('button[data-tab]');
    if (button) activate(button.dataset.tab);
  });

  activate(location.hash.slice(1) || TABS[0].id);
}

function activate(tabId) {
  if (!TABS.some(t => t.id === tabId)) tabId = TABS[0].id;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  document.querySelectorAll('#app > section').forEach(s => s.classList.toggle('active', s.id === tabId));
  history.replaceState(null, '', `#${tabId}`);
}

mount();
