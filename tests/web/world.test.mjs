import test from "node:test";
import assert from "node:assert/strict";
import {
  World, Input, UPGRADES, comboMultiplier, quietWorld, ARENA_X1,
} from "../../public/js/world.js";

test("déplacement joueur et limites d'arène", () => {
  const w = quietWorld();
  const x0 = w.player.x;
  for (let i = 0; i < 30; i++) w.update(1 / 60, new Input([1, 0]));
  assert.ok(w.player.x > x0);
  for (let i = 0; i < 600; i++) w.update(1 / 60, new Input([1, 0]));
  assert.ok(w.player.x <= ARENA_X1 - w.player.r + 1e-6);
});

test("tir et cadence", () => {
  const w = quietWorld();
  for (let i = 0; i < 60; i++) w.update(1 / 60, new Input([0, 0], [w.player.x, 0], true));
  assert.ok(w.shots >= 5 && w.shots <= 8);
  assert.ok(w.pbullets.every((b) => b.vy < 0));
});

test("collision projectile détruit un virus", () => {
  const w = quietWorld();
  const e = w.spawn_enemy("ver", w.player.x, w.player.y - 150);
  e.spawn_anim = 0;
  e.speed = 0;
  for (let i = 0; i < 90; i++) w.update(1 / 60, new Input([0, 0], [e.x, e.y], true));
  assert.ok(e.dead && w.kills >= 1 && w.score > 0 && w.hits >= 1);
});

test("contact virus blesse le joueur", () => {
  const w = quietWorld();
  const e = w.spawn_enemy("trojan", w.player.x + 5, w.player.y);
  e.spawn_anim = 0;
  w.update(1 / 60, new Input());
  assert.equal(w.player.hp, w.player.max_hp - 1);
  assert.ok(w.player.invuln > 0);
  const hp = w.player.hp;
  w.update(1 / 60, new Input());
  assert.equal(w.player.hp, hp);
});

test("dash invincible puis recharge", () => {
  const w = quietWorld();
  w.update(1 / 60, new Input([1, 0], undefined, false, true));
  assert.ok(w.player.dashing && w.player.invulnerable);
  assert.ok(w.player.dash_cd > 0);
  assert.ok(w.pop_events().includes("dash"));
  const e = w.spawn_enemy("trojan", w.player.x, w.player.y);
  e.spawn_anim = 0;
  w.update(1 / 60, new Input([1, 0]));
  assert.equal(w.player.hp, w.player.max_hp);
  assert.equal(w.try_dash(new Input([1, 0])), false);
});

test("bouclier absorbe un coup", () => {
  const w = quietWorld();
  w.apply_upgrade("bouclier");
  assert.equal(w.player.shield, 1);
  w.hurt();
  assert.equal(w.player.hp, w.player.max_hp);
  assert.equal(w.player.shield, 0);
});

test("mort et game over", () => {
  const w = quietWorld();
  w.player.hp = 1;
  w.hurt();
  assert.equal(w.dead, true);
  for (let i = 0; i < 200; i++) w.update(1 / 60, new Input());
  assert.equal(w.game_over, true);
});

test("multiplicateur de combo", () => {
  assert.equal(comboMultiplier(0), 1);
  assert.equal(comboMultiplier(8), 2);
  assert.equal(comboMultiplier(200), 8);
});

test("combo augmente le score puis se réinitialise", () => {
  const w = quietWorld();
  for (let i = 0; i < 10; i++) {
    const e = w.spawn_enemy("ver", 200 + i * 30, 200);
    w.kill_enemy(e);
  }
  assert.equal(w.combo, 10);
  assert.equal(w.multiplier, 2);
  w.hurt();
  assert.equal(w.combo, 0);
});

test("purge vide les tirs et endommage", () => {
  const w = quietWorld();
  const e = w.spawn_enemy("trojan", w.player.x + 100, w.player.y);
  w.ebullets.push({ x: w.player.x + 50, y: w.player.y, vx: 0, vy: 0, r: 6, life: 5 });
  assert.equal(w.try_purge(), false);
  w.purge_charge = 1;
  assert.equal(w.try_purge(), true);
  assert.equal(w.ebullets.length, 0);
  assert.ok(e.hp < e.maxhp);
  assert.equal(w.purge_charge, 0);
});

test("fork bomb se divise et cheval de Troie libère des vers", () => {
  const w = quietWorld();
  const f = w.spawn_enemy("forkbomb", 300, 300);
  w.kill_enemy(f);
  assert.equal(w.enemies.filter((e) => e.kind === "fork_mini").length, 2);
  const t = w.spawn_enemy("trojan", 500, 300);
  w.kill_enemy(t);
  assert.equal(w.enemies.filter((e) => e.kind === "ver" && !e.dead).length, 3);
});

test("spyware tire", () => {
  const w = quietWorld();
  const s = w.spawn_enemy("spyware", w.player.x + 300, w.player.y);
  s.timer = 0;
  w.update(1 / 60, new Input());
  assert.equal(w.ebullets.length, 1);
});

test("progression des vagues", () => {
  const w = new World(3, 1);
  assert.equal(w.wave, 1);
  assert.ok(w.wave_queue.length > 0);
  const inp = new Input();
  for (let i = 0; i < 60 * 60; i++) {
    for (const e of w.enemies) {
      e.hp = 0;
      w.kill_enemy(e);
    }
    w.player.invuln = 1;
    w.update(1 / 60, inp);
    if (w.upgrade_ready) break;
  }
  assert.ok(w.upgrade_ready && w.wave_state === "upgrade");
  const choices = w.roll_upgrades(3);
  assert.equal(choices.length, 3);
  assert.equal(new Set(choices).size, 3);
  w.choose_upgrade(choices[0]);
  assert.equal(w.wave, 2);
  assert.equal(w.upgrade_ready, false);
});

test("nouveaux virus débloqués", () => {
  const w = new World(1, 1);
  assert.deepEqual(w.unlocked(1).map(([k]) => k), ["ver"]);
  const kinds = w.unlocked(6).map(([k]) => k);
  for (const k of ["forkbomb", "trojan", "spyware", "ransomware"]) assert.ok(kinds.includes(k));
});

test("vague de boss", () => {
  const w = new World(1, 5);
  assert.ok(w.is_boss_wave(5) && w.wave_queue[0] === "boss");
  assert.ok(w.pop_events().includes("boss_alert"));
  for (let i = 0; i < 60 * 5; i++) {
    w.player.invuln = 1;
    w.update(1 / 60, new Input());
    if (w.boss) break;
  }
  const b = w.boss;
  assert.ok(b && b.name === "ROOTKIT" && b.maxhp > 100);
  for (let i = 0; i < 60 * 12; i++) {
    w.player.invuln = 1;
    w.update(1 / 60, new Input());
  }
  assert.ok(b.cycle >= 2);
  w.kill_enemy(b);
  assert.equal(w.bosses_killed, 1);
  assert.equal(w.boss, null);
  assert.ok(w.pop_events().includes("boss_down"));
});

test("améliorations appliquées et plafonnées", () => {
  const w = quietWorld();
  const rate = w.player.fire_rate;
  assert.ok(w.apply_upgrade("cadence") && w.player.fire_rate > rate);
  w.apply_upgrade("multitir");
  assert.equal(w.player.multishot, 2);
  w.apply_upgrade("integrite");
  assert.equal(w.player.max_hp, 6);
  assert.equal(w.player.hp, 6);
  for (let i = 0; i < 10; i++) w.apply_upgrade("ricochet");
  assert.equal(w.player.levels.ricochet, UPGRADES.ricochet.max);
  assert.ok(!w.available_upgrades().includes("ricochet"));
  assert.throws(() => w.apply_upgrade("inexistant"));
});

test("13 patchs disponibles", () => {
  assert.equal(Object.keys(UPGRADES).length, 13);
});

test("multitir tire plusieurs projectiles", () => {
  const w = quietWorld();
  w.apply_upgrade("multitir");
  w.apply_upgrade("multitir");
  w.fire();
  assert.equal(w.pbullets.length, 3);
});

test("ricochet rebondit", () => {
  const w = quietWorld();
  w.apply_upgrade("ricochet");
  w.pbullets.push({ x: ARENA_X1 - 2, y: 300, vx: 800, vy: 0, dmg: 1, crit: false, pierce: 0, bounce: 1, hit: new Set(), life: 1 });
  w.update(1 / 60, new Input());
  assert.ok(w.pbullets.length && w.pbullets[0].vx < 0);
});

test("drone endommage les virus", () => {
  const w = quietWorld();
  w.apply_upgrade("drone");
  const [[dx, dy]] = w.drone_positions();
  const e = w.spawn_enemy("trojan", dx, dy);
  e.speed = 0;
  const hp = e.hp;
  w.update(1 / 60, new Input());
  assert.ok(e.hp < hp);
});

test("noms des 4 boss", () => {
  const names = [];
  for (const wave of [5, 10, 15, 20]) {
    const w = new World(1, wave);
    const e = w.spawn_enemy("boss", 400, 300);
    names.push(e.name);
  }
  assert.deepEqual(names, ["ROOTKIT", "BOTNET HYDRA", "ZERO-DAY", "VER DE MORRIS"]);
});
