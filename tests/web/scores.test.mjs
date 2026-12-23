import test from "node:test";
import assert from "node:assert/strict";
import { ScoreBoard, Settings } from "../../public/js/scores.js";

function mem() {
  const data = new Map();
  return {
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => data.set(k, String(v)),
  };
}

test("scores sauvegarde et lecture", () => {
  const storage = mem();
  const b = new ScoreBoard(storage);
  assert.deepEqual(b.entries, []);
  assert.equal(b.qualifies(10), true);
  assert.equal(b.add("Étienne", 5000, 7, 120, 300.5), 1);
  assert.equal(b.add("Bob", 9000, 9, 200, 400), 1);
  assert.equal(b.add("Zoé", 100, 1, 3, 10), 3);
  const b2 = new ScoreBoard(storage);
  assert.deepEqual(b2.entries.map((e) => e.nom), ["Bob", "Étienne", "Zoé"]);
});

test("top 10", () => {
  const b = new ScoreBoard(mem());
  for (let i = 0; i < 15; i++) b.add("J" + i, (i + 1) * 100);
  assert.equal(b.entries.length, 10);
  assert.equal(b.entries[0].score, 1500);
  assert.equal(b.qualifies(50), false);
  assert.equal(b.qualifies(10000), true);
});

test("fichier corrompu", () => {
  const storage = mem();
  storage.setItem("noyau-neon-scores", "{ceci n'est pas du json");
  const b = new ScoreBoard(storage);
  assert.deepEqual(b.entries, []);
  assert.ok(b.error);
  assert.equal(b.add("A", 10), 1);
});

test("réglages persistants et AZERTY par défaut", () => {
  const storage = mem();
  const s = new Settings(storage);
  assert.equal(s.get("disposition"), "AZERTY");
  assert.equal(s.get("dernier_nom"), "JOUEUR");
  s.set("disposition", "QWERTY");
  assert.equal(s.save(), true);
  assert.equal(new Settings(storage).get("disposition"), "QWERTY");
});
