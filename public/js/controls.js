/** Contrôles AZERTY / QWERTY / flèches — toujours actifs simultanément. */

export const LAYOUTS = ["AZERTY", "QWERTY"];

const UP_KEYS = new Set(["z", "w", "arrowup"]);
const DOWN_KEYS = new Set(["s", "arrowdown"]);
const LEFT_KEYS = new Set(["q", "a", "arrowleft"]);
const RIGHT_KEYS = new Set(["d", "arrowright"]);

const UP_CODES = new Set(["KeyW", "ArrowUp"]);
const DOWN_CODES = new Set(["KeyS", "ArrowDown"]);
const LEFT_CODES = new Set(["KeyA", "ArrowLeft"]);
const RIGHT_CODES = new Set(["KeyD", "ArrowRight"]);

export const DASH_CODES = new Set(["Space", "ShiftLeft", "ShiftRight"]);
export const PURGE_CODES = new Set(["KeyE"]);
export const PAUSE_CODES = new Set(["Escape", "KeyP"]);
export const CONFIRM_CODES = new Set(["Enter", "NumpadEnter", "Space"]);

const DIGIT_CODES = {
  Digit1: 0, Digit2: 1, Digit3: 2,
  Numpad1: 0, Numpad2: 1, Numpad3: 2,
};
const DIGIT_KEYS = {
  "1": 0, "2": 1, "3": 2,
  "&": 0, "é": 1, "\"": 2,
  "É": 1,
};

function keyOf(k) {
  return String(k || "").toLowerCase();
}

export function moveVector(keys, codes = []) {
  const keySet = keys instanceof Set ? keys : new Set(keys);
  const codeSet = codes instanceof Set ? codes : new Set(codes);
  const up = [...keySet].some((k) => UP_KEYS.has(keyOf(k))) || [...codeSet].some((c) => UP_CODES.has(c));
  const down = [...keySet].some((k) => DOWN_KEYS.has(keyOf(k))) || [...codeSet].some((c) => DOWN_CODES.has(c));
  const left = [...keySet].some((k) => LEFT_KEYS.has(keyOf(k))) || [...codeSet].some((c) => LEFT_CODES.has(c));
  const right = [...keySet].some((k) => RIGHT_KEYS.has(keyOf(k))) || [...codeSet].some((c) => RIGHT_CODES.has(c));
  const dx = (right ? 1 : 0) - (left ? 1 : 0);
  const dy = (down ? 1 : 0) - (up ? 1 : 0);
  if (dx && dy) return [dx * 0.7071, dy * 0.7071];
  return [dx, dy];
}

export function digitIndex(key, code) {
  if (code && Object.prototype.hasOwnProperty.call(DIGIT_CODES, code)) return DIGIT_CODES[code];
  if (key != null && Object.prototype.hasOwnProperty.call(DIGIT_KEYS, key)) return DIGIT_KEYS[key];
  const low = keyOf(key);
  if (Object.prototype.hasOwnProperty.call(DIGIT_KEYS, low)) return DIGIT_KEYS[low];
  return null;
}

export function isUp(ev) {
  return UP_KEYS.has(keyOf(ev.key)) || UP_CODES.has(ev.code);
}
export function isDown(ev) {
  return DOWN_KEYS.has(keyOf(ev.key)) || DOWN_CODES.has(ev.code);
}
export function isLeft(ev) {
  return LEFT_KEYS.has(keyOf(ev.key)) || LEFT_CODES.has(ev.code);
}
export function isRight(ev) {
  return RIGHT_KEYS.has(keyOf(ev.key)) || RIGHT_CODES.has(ev.code);
}

export function moveLabels(layout) {
  return layout === "QWERTY" ? ["W", "A", "S", "D"] : ["Z", "Q", "S", "D"];
}

export function moveLabel(layout) {
  return moveLabels(layout).join("");
}

export function otherLayout(layout) {
  return layout === "AZERTY" ? "QWERTY" : "AZERTY";
}

export function helpLines(layout) {
  return [
    [moveLabel(layout) + "  /  Flèches", "Se déplacer"],
    ["Souris", "Viser"],
    ["Clic gauche (maintenu)", "Tirer"],
    ["Espace  /  Maj  /  Clic droit", "Dash (invincible)"],
    ["E  /  Clic molette", "PURGE (jauge pleine)"],
    ["F", "Tir auto (jouer au clavier seul)"],
    ["Échap  /  P", "Pause"],
    ["Tab", "Basculer AZERTY / QWERTY"],
    ["M  /  N", "Musique  /  Effets sonores"],
    ["C  /  F11", "Effet CRT  /  Plein écran"],
  ];
}
