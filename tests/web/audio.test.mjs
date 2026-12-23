import test from "node:test";
import assert from "node:assert/strict";
import { makeSfx, makeMusic, RATE } from "../../public/js/audio.js";

test("synthèse des sons", () => {
  const sfx = makeSfx();
  for (const name of ["shoot", "hit", "explode", "dash", "pickup", "upgrade", "boss_alert", "gameover", "hurt", "purge"]) {
    assert.ok(sfx[name] && sfx[name].length > 100, name);
    let peak = 0;
    for (const v of sfx[name]) peak = Math.max(peak, Math.abs(v));
    assert.ok(peak <= 1.0001, name + " peak " + peak);
  }
});

test("musique synthwave", () => {
  const m = makeMusic();
  const seconds = m.length / RATE;
  assert.ok(seconds > 15 && seconds < 20, String(seconds));
  let peak = 0;
  for (const v of m) peak = Math.max(peak, Math.abs(v));
  assert.ok(peak <= 0.56, String(peak));
});
