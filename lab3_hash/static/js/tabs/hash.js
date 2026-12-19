// Вкладка «Хеш-функція» (п. 1): дайджест тексту або файлу, зміна одного байту,
// повна перевірка вимоги «зміна будь-якого байту змінює ≥ 30% результату»

import { api } from '../core/api.js';
import { $, esc, pickFile, onAction } from '../core/dom.js';
import { dropzone, bits, badge, kv } from '../core/components.js';

export const id = 'hash';
export const title = 'Хеш-функція';

const LIMIT = 64;              // байтів для повного перебору
const THRESHOLD = 30;
const encoder = new TextEncoder();

export const template = `
  <h2>Власна хеш-функція: дайджест 2, 4 та 8 біт</h2>
  <p class="lead">Вимога: зміна будь-якого байту тексту має змінювати не менше 30% бітів результату.
    Крок 1 — обчислити дайджест, крок 2 — змінити один байт і порівняти, крок 3 — перевірити
    всі можливі зміни всіх байтів тексту.</p>

  <div class="grid cols-2">
    <div class="card">
      <h3><span class="counter">1</span>Дайджест тексту</h3>
      <label>Текст (<span id="t-len">0</span> байт у UTF-8)</label>
      <textarea id="t-text" rows="3">Сума до сплати: 1000 грн</textarea>
      <button class="btn" id="t-go">Обчислити</button>
      <div class="err" id="t-err"></div>
      <div class="result" id="t-res"></div>
    </div>
    <div class="card">
      <h3>Дайджест файлу</h3>
      ${dropzone('h-file', 'Оберіть файл', 'документ, код або зображення')}
      <button class="btn" id="h-go">Обчислити</button>
      <div class="err" id="h-err"></div>
      <div class="result" id="h-res"></div>
    </div>
  </div>

  <div class="grid">
    <div class="card span-all">
      <h3><span class="counter">2</span>Зміна одного байту тексту</h3>
      <div class="row" style="align-items:flex-end">
        <div><label>Номер байту</label><input type="text" id="t-pos" value="29" style="width:110px"></div>
        <div><label>Нове значення (символ або 0x41)</label><input type="text" id="t-new" value="9" style="width:220px"></div>
        <button class="btn" id="t-change">Змінити байт</button>
      </div>
      <div class="note" id="t-byte"></div>
      <div class="err" id="t-cerr"></div>
      <div class="result" id="t-cres"></div>
    </div>

    <div class="card span-all">
      <h3><span class="counter">3</span>Перевірка всіх байтів тексту</h3>
      <p class="note" style="margin-top:0">Кожен байт тексту по черзі замінюється на кожне з 255 інших значень
        (до ${LIMIT} байт тексту). Для кожної довжини дайджесту показано середню зміну по всіх замінах
        і середню зміну для кожної позиції окремо.</p>
      <button class="btn" id="t-all">Перевірити всі заміни</button>
      <span class="note" id="t-time" style="margin-left:12px"></span>
      <div class="err" id="t-aerr"></div>
      <div class="grid result" id="t-ares"></div>
    </div>
  </div>`;

/* ---------- Допоміжне ---------- */

const hex = v => '0x' + v.toString(16).padStart(2, '0');

function digestTable(digests) {
  const rows = Object.entries(digests).map(([n, d]) =>
    `<tr><td>${n} біт</td><td>${bits(d.bin)}</td><td class="mono">0x${d.hex}</td></tr>`).join('');
  return `<table><tr><th>Довжина</th><th>Дайджест</th><th>Hex</th></tr>${rows}</table>`;
}

function updateByteInfo() {
  const data = encoder.encode($('t-text').value);
  $('t-len').textContent = data.length;
  const pos = parseInt($('t-pos').value, 10);
  if (pos >= 1 && pos <= data.length) {
    const b = data[pos - 1];
    const ch = b >= 32 && b < 127 ? ` «${esc(String.fromCharCode(b))}»` : ' (частина символу UTF-8)';
    $('t-byte').innerHTML = `Байт №${pos} з ${data.length}: ${hex(b)}${ch}`;
  } else {
    $('t-byte').textContent = `Номер байту має бути від 1 до ${data.length}`;
  }
}

/* ---------- Крок 2 ---------- */

function renderChange(j) {
  const rows = Object.entries(j.digests).map(([n, s]) => `
    <tr><td>${n} біт</td><td>${bits(s.before)}</td><td>${bits(s.after, s.before)}</td>
      <td>${s.changed_bits} з ${n}</td><td>${s.changed_percent}%</td>
      <td>${badge(s.changed_percent >= THRESHOLD, '≥ 30%', '< 30%')}</td></tr>`).join('');
  const s8 = j.digests['8'];
  return `
    ${kv([['Байт', `№${j.position}: ${hex(j.old_byte)} → ${hex(j.new_byte)}`],
          ['Новий текст', esc(j.changed_text)]])}
    <table>
      <tr><th>Довжина</th><th>До</th><th>Після</th><th>Змінено</th><th>%</th><th></th></tr>${rows}
    </table>
    <div style="margin-top:16px">${kv([
      ['Стан 32 біти, до', bits(s8.state_before, null, 'small')],
      ['Стан 32 біти, після', bits(s8.state_after, s8.state_before, 'small')],
      ['Змінено бітів стану', `${s8.state_changed_percent}%`],
    ])}</div>
    <div class="note">Окрема заміна для короткого дайджесту може змінити менше 30%: 256 значень байту
      потрапляють лише у 4, 16 або 256 можливих дайджестів. Тому вимогу перевіряє крок 3 — по всіх замінах.</div>`;
}

/* ---------- Крок 3 ---------- */

function positionChart(values) {
  const bars = values.map((v, i) =>
    `<div class="${v < THRESHOLD ? 'low' : ''}" style="height:${v}%" title="байт ${i + 1}: ${v}%"></div>`).join('');
  return `<div class="poschart">${bars}<em></em></div>
    <div class="axis"><span>байт 1</span><span>байт ${values.length}</span></div>`;
}

function resultCard(n, r) {
  return `
    <div class="card">
      <h3>${n} біт</h3>
      ${kv([
        ['Середня зміна', `<b>${r.mean_percent}%</b>`],
        ['Найгірша позиція', `${r.min_position_percent}%`],
        ['Замін зі зміною ≥ 30%', `${r.share_ge30_percent}%`],
        ['Вимога', badge(r.requirement_met, 'виконано', 'не виконано')],
      ])}
      <div class="note" style="margin-top:14px">Середня зміна для кожного байту тексту</div>
      ${positionChart(r.per_position_percent)}
    </div>`;
}

/* ---------- Ініціалізація ---------- */

export function init() {
  ['t-text', 't-pos'].forEach(i => $(i).addEventListener('input', updateByteInfo));
  updateByteInfo();

  onAction('t-go', 't-err', async () => {
    const j = await api.textHash($('t-text').value);
    $('t-res').innerHTML = digestTable(j.digests) +
      `<div class="note">Внутрішній 32-бітовий стан (8-бітовий варіант): <span class="mono">${j.digests['8'].state32}</span></div>`;
  });

  onAction('h-go', 'h-err', async () => {
    const j = await api.hash(pickFile('h-file'));
    $('h-res').innerHTML = kv([['Файл', esc(j.filename)], ['Розмір', `${j.size} байт`]]) + digestTable(j.digests);
  });

  onAction('t-change', 't-cerr', async () => {
    $('t-cres').innerHTML = renderChange(await api.textChange($('t-text').value, $('t-pos').value, $('t-new').value));
  });

  onAction('t-all', 't-aerr', async () => {
    $('t-time').textContent = 'Виконується...';
    $('t-ares').innerHTML = '';
    try {
      const j = await api.textCheckAll($('t-text').value);
      $('t-time').textContent = `${j.changes} замін × 3 довжини, ${j.seconds} с`;
      $('t-ares').innerHTML = Object.entries(j.results).map(([n, r]) => resultCard(n, r)).join('');
    } catch (e) {
      $('t-time').textContent = '';
      throw e;
    }
  });
}
