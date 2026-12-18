/* calculator.js — вкладка «Перевірка»: незалежний розрахунок формул RSA у браузері (BigInt). */

import { $, bigNumber, showToast } from "./dom.js";
import { store } from "./store.js";

/** Піднесення до степеня за модулем методом «квадрат і множення». */
export function browserModPow(base, exponent, modulus) {
  if (modulus === 1n) return 0n;
  let result = 1n;
  base %= modulus;
  while (exponent > 0n) {
    if (exponent & 1n) result = (result * base) % modulus;
    base = (base * base) % modulus;
    exponent >>= 1n;
  }
  return result;
}

let lastCipher = null;

export function fillCalculatorFromKeys() {
  const trace = store.device?.key_trace;
  if (!trace) return;
  $("cN").value = trace.n;
  $("cE").value = trace.e;
  $("cD").value = trace.d;
}

function readCalculatorFields() {
  try {
    return {
      n: BigInt($("cN").value.trim()), e: BigInt($("cE").value.trim() || "0"),
      d: BigInt($("cD").value.trim() || "0"), m: BigInt($("cM").value.trim()),
    };
  } catch {
    showToast("Поля мають містити цілі числа", true);
    return null;
  }
}

function calculateEncryption() {
  const v = readCalculatorFields();
  if (!v) return;
  if (v.m >= v.n) return showToast("M має бути меншим за N", true);
  lastCipher = browserModPow(v.m, v.e, v.n);
  $("calcOut").innerHTML = `C = ${v.m}<sup>E</sup> mod N =<br>${bigNumber(lastCipher.toString())}`;
}

function calculateDecryption() {
  const v = readCalculatorFields();
  if (!v) return;
  if (lastCipher === null) lastCipher = browserModPow(v.m, v.e, v.n);
  const restored = browserModPow(lastCipher, v.d, v.n);
  const ok = restored === v.m;
  $("calcOut").innerHTML = `C = ${bigNumber(lastCipher.toString())}
    M′ = C<sup>D</sup> mod N = ${restored}<br>
    <span class="${ok ? "ok" : "bad"}">${ok
      ? "✓ M′ = M — шифрування і розшифрування узгоджені"
      : "✗ M′ ≠ M — ключі не є узгодженою парою"}</span>`;
  lastCipher = null;
}

export function initCalculator() {
  $("btnCalcEnc").addEventListener("click", calculateEncryption);
  $("btnCalcDec").addEventListener("click", calculateDecryption);
  $("btnFillKeys").addEventListener("click", () => {
    if (!store.device?.key_trace) return showToast("На пристрої ще немає ключів", true);
    fillCalculatorFromKeys();
  });
  ["cN", "cE", "cM"].forEach((id) => $(id).addEventListener("input", () => (lastCipher = null)));
}
