// Повторювані фрагменти розмітки та їхня поведінка

import { esc, fmtSize } from './dom.js';

/* ---------- Розмітка ---------- */

export const dropzone = (id, title, hint = '') =>
  `<label class="drop" data-drop><input type="file" id="${id}"><strong>${title}</strong>${hint}</label>`;

export const segment = (name, values, selected) =>
  `<div class="seg" data-seg="${name}">${values.map(v =>
    `<button type="button" data-v="${v}" class="${v === selected ? 'on' : ''}">${v}</button>`).join('')}</div>`;

export const bitsSegment = name => segment(name, [2, 4, 8], 8);

/** Дайджест побітово; other — значення для порівняння (відмінні біти підсвічуються). */
export function bits(value, other, extraClass = '') {
  const cells = [...value].map((c, i) => {
    const cls = [c === '1' ? 'one' : '', other && other[i] !== c ? 'diff' : ''].join(' ').trim();
    return `<i class="${cls}">${c}</i>`;
  });
  return `<span class="bits ${extraClass}">${cells.join('')}</span>`;
}

export const badge = (ok, yesText, noText) =>
  `<span class="badge ${ok ? 'yes' : ''}">${ok ? yesText : noText}</span>`;

/** Список пар «назва — значення»; значення вставляються як HTML. */
export const kv = pairs =>
  `<div class="kv">${pairs.map(([k, v]) => `<div>${k}</div><div>${v}</div>`).join('')}</div>`;

/* ---------- Поведінка ---------- */

/** Перемикачі .seg: клік робить кнопку активною. */
export function initSegments(root) {
  root.querySelectorAll('[data-seg]').forEach(group => {
    group.querySelectorAll('button').forEach(button => {
      button.addEventListener('click', () => {
        group.querySelectorAll('button').forEach(b => b.classList.toggle('on', b === button));
      });
    });
  });
}

export function segValue(name) {
  return document.querySelector(`[data-seg="${name}"] .on`).dataset.v;
}

/** Зони завантаження: показ імені файлу і підтримка перетягування. */
export function initDropzones(root) {
  root.querySelectorAll('[data-drop]').forEach(zone => {
    const input = zone.querySelector('input');
    const title = zone.querySelector('strong');
    const defaultTitle = title.textContent;
    const show = () => {
      const f = input.files[0];
      title.innerHTML = f ? `${esc(f.name)} · ${fmtSize(f.size)}` : defaultTitle;
    };
    input.addEventListener('change', show);
    zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('over'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('over'));
    zone.addEventListener('drop', e => {
      e.preventDefault();
      zone.classList.remove('over');
      input.files = e.dataTransfer.files;
      show();
    });
  });
}
