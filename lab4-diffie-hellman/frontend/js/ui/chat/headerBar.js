// Шапка: поточний користувач, стан з'єднання, вкладки для вузького екрана.

import { clearElement, createElement } from '../../utils/dom.js';

const STATUS_LABELS = {
  connecting: 'підключення',
  online: 'онлайн',
  offline: 'немає з\u2019єднання',
};

export function renderSelfBadge(container, self) {
  clearElement(container);
  container.style.setProperty('--user-color', self.color);
  container.append(
    createElement('span', { className: 'user-dot', style: { '--user-color': self.color } }),
    createElement('span', { text: self.name }),
  );
}

export function renderConnectionStatus(element, status) {
  element.textContent = STATUS_LABELS[status] ?? status;
  element.dataset.status = status;
}

export function setupMobileTabs({ tabsContainer, layout }) {
  const buttons = tabsContainer.querySelectorAll('[data-tab]');
  function activate(tabName) {
    layout.dataset.activeTab = tabName;
    for (const button of buttons) {
      button.classList.toggle('tabs__button--active', button.dataset.tab === tabName);
    }
  }
  for (const button of buttons) {
    button.addEventListener('click', () => activate(button.dataset.tab));
  }
  activate('messages');
}
