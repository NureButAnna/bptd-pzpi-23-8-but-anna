// Панелі «Загальновідомі параметри» та «Моя пара ключів».

import { clearElement, createElement, createValueRow } from '../../utils/dom.js';
import { maskSecret } from '../../utils/format.js';

let isPrivateKeyVisible = false;

export function renderParametersPanel(container, parameters) {
  clearElement(container);
  container.append(
    createElement('h2', { className: 'panel__title', text: 'Загальновідомі параметри' }),
    createValueRow('Q, просте число', parameters.prime.toString()),
    createValueRow('A, примітивний корінь Q', parameters.generator.toString()),
    createValueRow('Розмір Q', `${parameters.bits} біт`),
  );
}

export function renderOwnKeysPanel(container, { privateKey, publicKey }) {
  clearElement(container);
  if (privateKey === undefined || privateKey === null) return;

  const privateKeyText = privateKey.toString();
  const toggleButton = createElement('button', {
    className: 'button button--ghost button--small',
    text: isPrivateKeyVisible ? 'Сховати' : 'Показати',
    attributes: { type: 'button' },
    onClick: () => {
      isPrivateKeyVisible = !isPrivateKeyVisible;
      renderOwnKeysPanel(container, { privateKey, publicKey });
    },
  });

  container.append(
    createElement('div', { className: 'panel__header' }, [
      createElement('h2', { className: 'panel__title', text: 'Моя пара ключів' }),
      toggleButton,
    ]),
    createValueRow(
      'X, закритий ключ (не передається)',
      isPrivateKeyVisible ? privateKeyText : maskSecret(privateKeyText),
      { muted: !isPrivateKeyVisible },
    ),
    createValueRow('Y = A^X mod Q, відкритий ключ', publicKey.toString()),
  );
}
