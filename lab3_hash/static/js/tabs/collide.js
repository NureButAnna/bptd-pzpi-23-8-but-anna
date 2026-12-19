// Вкладка «Колізія»: підбір nonce, щоб дайджест зміненого файлу збігся з оригіналом

import { api } from '../core/api.js';
import { $, esc, pickFile, onAction } from '../core/dom.js';
import { dropzone, bitsSegment, segValue, bits, kv } from '../core/components.js';

export const id = 'collide';
export const title = 'Колізія';

export const template = `
  <h2>Автоматична колізія</h2>
  <p class="lead">Програма вбудовує nonce у місце, яке не впливає на відображення файлу (коментар ZIP-архіву
    для DOCX, чанк tEXt для PNG, сегмент COM для JPEG, рядок-коментар для коду), і перебирає його, доки
    дайджест зміненого файлу не збіжиться з оригіналом.</p>
  <div class="grid">
    <div class="card">
      <h3>Вхідні файли</h3>
      ${dropzone('x-o', 'Оригінал', 'еталонний дайджест береться з нього')}
      <div class="gap"></div>
      ${dropzone('x-m', 'Змінений файл', 'до нього буде додано nonce')}
      <label>Довжина дайджесту</label>
      ${bitsSegment('x-bits')}
      <button class="btn" id="x-go">Знайти колізію</button>
      <div class="err" id="x-err"></div>
    </div>
    <div class="card">
      <h3>Результат</h3>
      <div id="x-res" class="note">Результат підбору з’явиться тут.</div>
    </div>
  </div>`;

let downloadUrl = null;

function base64ToBlob(b64) {
  return new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))]);
}

function render(j, url) {
  return `
    ${kv([
      ['Цільовий', bits(j.target)],
      ['Отриманий', bits(j.digest)],
      ['Спроб', `${j.attempts} (очікувано ~${2 ** j.bits})`],
      ['Час', `${j.seconds} с`],
      ['Метод', esc(j.method)],
      ['Nonce', `<span class="mono">${esc(j.nonce)}</span>`],
      ['Розмір', `${j.size_modified} → ${j.size_forged} байт`],
    ])}
    <p style="margin:16px 0 0"><a class="dl" href="${url}" download="${esc(j.filename)}">Завантажити ${esc(j.filename)}</a></p>`;
}

export function init() {
  onAction('x-go', 'x-err', async () => {
    const j = await api.collide(pickFile('x-o'), pickFile('x-m'), segValue('x-bits'));
    if (downloadUrl) URL.revokeObjectURL(downloadUrl);   // звільняємо попередній файл
    downloadUrl = URL.createObjectURL(base64ToBlob(j.data_b64));
    $('x-res').innerHTML = render(j, downloadUrl);
  });
}
