/* decrypt-demo.js — покрокова демонстрація розшифрування повідомлення з «Вхідних». */

import { bigNumber, blocksTable, escapeHtml, shortNum } from "./dom.js";

const STEP_DELAY = 0.6;          // секунди між появою етапів
const ROW_DELAY = 0.12;          // секунди між появою рядків таблиці
const FULL_TRACE_LIMIT = 64;     // скільки кроків «квадрат і множення» показуємо повністю

/** Розклад анімації (с): ключ → таблиця блоків (рядки по черзі) → байти → текст. */
function demoTimeline(rowCount) {
  const rowsStart = STEP_DELAY + 0.3;
  const rowsEnd = rowsStart + Math.min(rowCount, 20) * ROW_DELAY;
  const bytesAt = rowsEnd + 0.3;
  return { stepDelays: [0, STEP_DELAY, bytesAt, bytesAt + STEP_DELAY], rowsStart, total: bytesAt + STEP_DELAY + 0.45 };
}

/** Тривалість анімації (мс) — щоб не перемальовувати список, поки вона триває. */
export function demoDuration(entry) {
  return Math.round(demoTimeline(entry.cipher_blocks.length).total * 1000);
}

function step(index, title, formula, body, animate, delaySeconds) {
  const delay = animate ? `style="--d:${delaySeconds.toFixed(2)}s"` : "";
  return `<div class="demo-step ${animate ? "animate" : ""}" ${delay}>
    <div class="demo-num">${index + 1}</div>
    <div class="demo-content"><div class="step-title">${title}</div>
      ${formula ? `<div class="step-formula">${formula}</div>` : ""}${body}</div></div>`;
}

/** Таблиця з рядками, що з'являються по черзі. */
function animatedTable(headers, rows, startDelay, animate) {
  const body = rows.map((cells, i) => {
    const style = animate ? ` class="row-in" style="--d:${(startDelay + Math.min(i, 20) * ROW_DELAY).toFixed(2)}s"` : "";
    return `<tr${style}><td>${i + 1}</td>${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`;
  }).join("");
  return `<table class="blocks"><tr><th>i</th>${headers.map((h) => `<th>${h}</th>`).join("")}</tr>${body}</table>`;
}

/** Протокол обчислення C1^D mod N методом «квадрат і множення». */
function powerTrace(dec, c1) {
  const shown = dec.power_steps.length;
  const rows = dec.power_steps.map((s) => [
    s.bit_index, s.bit,
    s.bit === "1" ? "результат × основа" : "—",
    shortNum(s.result), shortNum(s.base),
  ]);
  const table = blocksTable(["біт D", "дія", "результат", "основа (далі ²)"],
    [rows.map((r) => r[1]), rows.map((r) => r[2]), rows.map((r) => r[3]), rows.map((r) => r[4])]);
  const more = dec.power_steps_total > shown
    ? `<div class="hint">… показано ${shown} з ${dec.power_steps_total} кроків.</div>` : "";
  const full = dec.power_steps_total <= FULL_TRACE_LIMIT && dec.power_steps_total <= 20;
  return `<details class="trace" ${full ? "open" : ""}>
    <summary>Обчислення C<sub>1</sub><sup>D</sup> mod N для блоку 1 (C<sub>1</sub> = ${shortNum(c1)})</summary>
    <div class="hint">D: ${dec.d_bits} біт → ${dec.power_steps_total} піднесень до квадрата, ${dec.power_multiplications} множень</div>
    ${table}${more}</details>`;
}

/** HTML демонстрації. animate = true лише одразу після натискання «Розшифрувати». */
export function renderDecryptionDemo(entry, animate = false) {
  const dec = entry.decryption;
  const timeline = demoTimeline(entry.cipher_blocks.length);
  const at = (i) => timeline.stepDelays[i];

  const bytesColumn = (i) => dec.byte_chunks ? `<span class="hex">${dec.byte_chunks[i]}</span>` : "—";
  const blockRows = entry.cipher_blocks.map((c, i) => [shortNum(c), shortNum(dec.plain_blocks[i]), bytesColumn(i)]);

  const steps = [
    step(0, "Взято закритий ключ цього пристрою", "S = (D, N)",
      bigNumber(dec.d, "D =") + bigNumber(dec.n, "N ="), animate, at(0)),
    step(1, "Кожен блок піднесено до степеня D за модулем N",
      `M<sub>i</sub> = C<sub>i</sub><sup>D</sup> mod N, потім число M<sub>i</sub> → до ${dec.block_size} байт (big-endian)`,
      animatedTable(["C<sub>i</sub> (шифротекст)", "M<sub>i</sub> = C<sub>i</sub><sup>D</sup> mod N", "байти (hex)"],
        blockRows, timeline.rowsStart, animate) + powerTrace(dec, entry.cipher_blocks[0]), animate, at(1)),
  ];

  if (dec.byte_chunks) {
    steps.push(step(2, "Байти всіх блоків об'єднано", `${entry.length} байт`,
      `<div class="num hex-all">${dec.byte_chunks.join(" ")}</div>`, animate, at(2)));
  }

  steps.push(dec.error
    ? step(steps.length, "Текст відновити не вдалося", "",
        `<div class="result error">✗ ${escapeHtml(dec.error)}</div>`, animate, at(3))
    : step(steps.length, "Байти декодовано як текст UTF-8", "",
        `<div class="result">«${escapeHtml(dec.text)}»</div>`, animate, at(3)));

  return `<div class="demo">${steps.join("")}
    <div class="demo-foot">Розшифровано за ${dec.elapsed_ms} мс ·
      <button class="link btn-decrypt" data-id="${entry.id}">розшифрувати ще раз</button></div></div>`;
}
