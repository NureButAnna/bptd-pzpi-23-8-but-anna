// Вкладка «RSA-підпис»: генерація ключів, підпис дайджесту, перевірка підпису

import { api } from '../core/api.js';
import { $, esc, pickFile, onAction } from '../core/dom.js';
import { dropzone, segment, bitsSegment, segValue, bits, badge, kv } from '../core/components.js';

export const id = 'rsa';
export const title = 'RSA-підпис';

export const template = `
  <h2>Цифровий підпис дайджесту (RSA)</h2>
  <p class="lead">Власна реалізація RSA: генерація ключів (тест Міллера–Рабіна), підпис s = EM<sup>d</sup> mod n,
    перевірка s<sup>e</sup> mod n = EM. Дайджест кодується у блок довжини модуля:
    00 01 FF…FF 00 || «HASH-n:» || дайджест.</p>
  <div class="grid">
    <div class="card">
      <h3>1. Ключі</h3>
      <div class="row">
        ${segment('k-bits', [512, 1024, 2048], 1024)}
        <button class="btn" id="k-go">Згенерувати</button>
      </div>
      <label>Модуль n (hex)</label><textarea id="k-n" rows="3"></textarea>
      <label>Відкрита експонента e (hex)</label><input type="text" id="k-e" value="10001">
      <label>Закрита експонента d (hex)</label><textarea id="k-d" rows="3"></textarea>
      <div class="note" id="k-info"></div>
    </div>
    <div class="card">
      <h3>2. Підпис</h3>
      ${dropzone('s-file', 'Документ для підпису')}
      <label>Довжина дайджесту</label>
      ${bitsSegment('s-bits')}
      <button class="btn" id="s-go">Підписати</button>
      <div class="err" id="s-err"></div>
      <div class="result" id="s-res"></div>
    </div>
    <div class="card">
      <h3>3. Перевірка підпису</h3>
      ${dropzone('r-file', 'Отриманий документ')}
      <label>Підпис (hex)</label><textarea id="r-sig" rows="3"></textarea>
      <button class="btn" id="r-go">Перевірити</button>
      <div class="err" id="r-err"></div>
      <div class="result" id="r-res"></div>
    </div>
  </div>`;

const key = () => ({ n: $('k-n').value, e: $('k-e').value, d: $('k-d').value });

async function generate() {
  $('k-info').textContent = 'Генерація...';
  const j = await api.keygen(segValue('k-bits'));
  $('k-n').value = j.public.n;
  $('k-e').value = j.public.e;
  $('k-d').value = j.private.d;
  $('k-info').textContent = `Модуль ${j.bits} біт, згенеровано за ${j.ms} мс`;
}

async function sign() {
  const { n, d } = key();
  const j = await api.sign(pickFile('s-file'), segValue('s-bits'), n, d);
  $('r-sig').value = j.signature;
  $('s-res').innerHTML = `
    ${kv([['Дайджест', bits(j.digest)]])}
    <label>Підпис s (hex)</label><textarea rows="4" readonly>${esc(j.signature)}</textarea>
    <div class="note">Підпис скопійовано в поле перевірки.</div>`;
}

async function verify() {
  const { n, e } = key();
  // довжина дайджесту та сама, що й під час підпису
  const j = await api.verifySig(pickFile('r-file'), segValue('s-bits'), n, e, $('r-sig').value);
  $('r-res').innerHTML = kv([
    ['Дайджест', bits(j.digest)],
    ['Результат', badge(j.valid, 'Підпис дійсний', 'Підпис недійсний')],
  ]);
}

export function init() {
  onAction('k-go', null, generate);
  onAction('s-go', 's-err', sign);
  onAction('r-go', 'r-err', verify);
}
