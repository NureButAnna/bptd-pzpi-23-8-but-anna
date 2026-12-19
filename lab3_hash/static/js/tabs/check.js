// Вкладка «Перевірка цілісності»: еталонний дайджест і порівняння двох файлів

import { api } from '../core/api.js';
import { $, pickFile, onAction } from '../core/dom.js';
import { dropzone, bitsSegment, segValue, bits, badge, kv } from '../core/components.js';

export const id = 'check';
export const title = 'Перевірка цілісності';

export const template = `
  <h2>Перевірка цілісності</h2>
  <p class="lead">Порівняння файлу з еталонним дайджестом або двох версій файлу між собою.
    Підсвічені біти відрізняються.</p>
  <div class="grid">
    <div class="card">
      <h3>Файл та еталонний дайджест</h3>
      ${dropzone('v-file', 'Оберіть файл', 'для перевірки')}
      <label>Довжина дайджесту</label>
      ${bitsSegment('v-bits')}
      <label>Еталонне значення (двійкове)</label>
      <input type="text" id="v-exp" placeholder="наприклад 01100100">
      <button class="btn" id="v-go">Перевірити</button>
      <div class="err" id="v-err"></div>
      <div class="result" id="v-res"></div>
    </div>
    <div class="card">
      <h3>Порівняння двох файлів</h3>
      ${dropzone('c-a', 'Файл A', 'оригінал')}
      <div class="gap"></div>
      ${dropzone('c-b', 'Файл B', 'змінена версія')}
      <button class="btn" id="c-go">Порівняти</button>
      <div class="err" id="c-err"></div>
      <div class="result" id="c-res"></div>
    </div>
  </div>`;

function renderVerify(j) {
  return kv([
    ['Еталон', bits(j.expected)],
    ['Обчислено', bits(j.actual, j.expected)],
    ['Висновок', badge(j.match, 'Цілісність підтверджено', 'Цілісність порушено')],
  ]);
}

function renderCompare(j) {
  const rows = Object.entries(j.comparison).map(([n, c]) => `
    <tr><td>${n}</td><td>${bits(c.a)}</td><td>${bits(c.b, c.a)}</td>
      <td>${c.equal ? badge(true, 'збіг', '') : `${c.changed_percent}%`}</td></tr>`).join('');
  return `
    <div class="note" style="margin-top:0">Вміст файлів ${j.identical_bytes ? 'ідентичний' : 'відрізняється'}
      (${j.a.size} та ${j.b.size} байт)</div>
    <table><tr><th>Біт</th><th>A</th><th>B</th><th>Змінено</th></tr>${rows}</table>`;
}

export function init() {
  onAction('v-go', 'v-err', async () => {
    const j = await api.verify(pickFile('v-file'), segValue('v-bits'), $('v-exp').value);
    $('v-res').innerHTML = renderVerify(j);
  });
  onAction('c-go', 'c-err', async () => {
    const j = await api.compare(pickFile('c-a'), pickFile('c-b'));
    $('c-res').innerHTML = renderCompare(j);
  });
}
