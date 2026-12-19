// Загальновідомі параметри та їх повторна генерація.

import { clearElement, createElement, createValueRow } from '../../utils/dom.js';

export function setupParametersControl({ select, button, supportedBits, onRegenerate }) {
  clearElement(select);
  for (const bits of supportedBits) {
    select.append(createElement('option', { text: `${bits} біт`, attributes: { value: String(bits) } }));
  }

  button.addEventListener('click', async () => {
    button.disabled = true;
    const originalText = button.textContent;
    button.textContent = 'Генерація...';
    try {
      await onRegenerate(Number(select.value));
    } finally {
      button.disabled = false;
      button.textContent = originalText;
    }
  });
}

export function renderParametersValues(container, select, parameters) {
  clearElement(container);
  container.append(
    createValueRow('Q, просте число', parameters.prime),
    createValueRow('A, примітивний корінь Q', parameters.generator),
  );
  select.value = String(parameters.bits);
}
