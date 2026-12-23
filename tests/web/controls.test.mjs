import test from "node:test";
import assert from "node:assert/strict";
import * as controls from "../../public/js/controls.js";

test("déplacements AZERTY QWERTY flèches", () => {
  assert.deepEqual(controls.moveVector(new Set(["z"])), [0, -1]);
  assert.deepEqual(controls.moveVector(new Set(["q"])), [-1, 0]);
  assert.deepEqual(controls.moveVector(new Set(["s"])), [0, 1]);
  assert.deepEqual(controls.moveVector(new Set(["d"])), [1, 0]);
  assert.deepEqual(controls.moveVector(new Set(["w"])), [0, -1]);
  assert.deepEqual(controls.moveVector(new Set(["a"])), [-1, 0]);
  assert.deepEqual(controls.moveVector(new Set(["ArrowUp"])), [0, -1]);
  assert.deepEqual(controls.moveVector(new Set(["ArrowLeft"])), [-1, 0]);
});

test("positions physiques WASD même si la touche produit un autre caractère", () => {
  assert.deepEqual(controls.moveVector(new Set(), new Set(["KeyW"])), [0, -1]);
  assert.deepEqual(controls.moveVector(new Set(), new Set(["KeyA"])), [-1, 0]);
});

test("diagonale normalisée et touches opposées", () => {
  const [dx, dy] = controls.moveVector(new Set(["z", "d"]));
  assert.ok(Math.abs(Math.hypot(dx, dy) - 1) < 1e-3);
  assert.ok(dx > 0 && dy < 0);
  assert.deepEqual(controls.moveVector(new Set(["q", "d"])), [0, 0]);
});

test("chiffres AZERTY sans Maj", () => {
  assert.equal(controls.digitIndex("&", "Digit1"), 0);
  assert.equal(controls.digitIndex("é", ""), 1);
  assert.equal(controls.digitIndex("\"", ""), 2);
  assert.equal(controls.digitIndex("", "Digit2"), 1);
  assert.equal(controls.digitIndex("3", ""), 2);
  assert.equal(controls.digitIndex("x", "KeyX"), null);
});

test("étiquettes de disposition", () => {
  assert.equal(controls.moveLabel("AZERTY"), "ZQSD");
  assert.equal(controls.moveLabel("QWERTY"), "WASD");
  assert.equal(controls.otherLayout("AZERTY"), "QWERTY");
});
