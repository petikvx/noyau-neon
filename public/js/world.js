/** Logique pure du jeu : joueur, virus, vagues, boss, patchs, combos. */

export const ARENA_X0 = 24, ARENA_Y0 = 84, ARENA_X1 = 1256, ARENA_Y1 = 700;
export const ARENA_CX = (ARENA_X0 + ARENA_X1) / 2;
export const ARENA_CY = (ARENA_Y0 + ARENA_Y1) / 2;

export const C_PLAYER = [0, 240, 255];
export const C_WORM = [80, 255, 140];
export const C_TROJAN = [255, 160, 40];
export const C_SPY = [190, 110, 255];
export const C_FORK = [255, 80, 200];
export const C_RANSOM = [255, 60, 70];
export const C_BOSS = [255, 40, 120];
export const C_EBULLET = [255, 70, 160];
export const C_BIT = [90, 255, 160];

export const BOSS_NAMES = ["ROOTKIT", "BOTNET HYDRA", "ZERO-DAY", "VER DE MORRIS"];

export const ENEMY_TYPES = {
  ver:        { nom: "Ver",             hp: 2.0,  speed: 150, r: 11, score: 10,   color: C_WORM },
  fork_mini:  { nom: "Fork",            hp: 1.0,  speed: 185, r: 8,  score: 5,    color: C_FORK },
  forkbomb:   { nom: "Fork bomb",       hp: 4.0,  speed: 95,  r: 16, score: 25,   color: C_FORK },
  trojan:     { nom: "Cheval de Troie", hp: 9.0,  speed: 68,  r: 21, score: 45,   color: C_TROJAN },
  spyware:    { nom: "Spyware",         hp: 3.0,  speed: 115, r: 13, score: 30,   color: C_SPY },
  ransomware: { nom: "Ransomware",      hp: 5.0,  speed: 85,  r: 15, score: 50,   color: C_RANSOM },
  boss:       { nom: "Boss",            hp: 150.0, speed: 70, r: 46, score: 2500, color: C_BOSS },
};

export const UPGRADES = {
  cadence:     { nom: "Overclock",             desc: "Cadence de tir +22\u00a0%", max: 6, icone: "»" },
  degats:      { nom: "Payload renforcé",      desc: "Dégâts des projectiles +30\u00a0%", max: 6, icone: "✦" },
  multitir:    { nom: "Multi-thread",          desc: "+1 projectile tiré en éventail", max: 4, icone: "⋔" },
  perforation: { nom: "Perforation",           desc: "Les projectiles traversent un ennemi de plus", max: 3, icone: "➶" },
  vitesse:     { nom: "Bus rapide",            desc: "Vitesse de déplacement +12\u00a0%", max: 4, icone: "➤" },
  integrite:   { nom: "Redondance RAID",       desc: "Intégrité max +1 et réparation complète", max: 4, icone: "♥" },
  dash:        { nom: "Saut de contexte",      desc: "Recharge du dash 22\u00a0% plus rapide", max: 3, icone: "⚡" },
  bouclier:    { nom: "Pare-feu",              desc: "Bouclier qui absorbe un coup et se recharge", max: 3, icone: "⬡" },
  ricochet:    { nom: "Ricochet",              desc: "Les projectiles rebondissent sur les murs", max: 2, icone: "↯" },
  drone:       { nom: "Daemon orbital",        desc: "Un drone en orbite qui détruit virus et tirs", max: 3, icone: "◎" },
  critique:    { nom: "Exploit critique",      desc: "+10\u00a0% de chance de coup critique (×2,5)", max: 4, icone: "✸" },
  aimant:      { nom: "Aimant à octets",       desc: "Rayon de collecte des octets +60\u00a0%", max: 3, icone: "⊕" },
  purge:       { nom: "Antivirus heuristique", desc: "La jauge de PURGE se remplit 35\u00a0% plus vite", max: 3, icone: "☢" },
};

export const COMBO_WINDOW = 2.6;

export function clamp(v, a, b) {
  return v < a ? a : v > b ? b : v;
}

export function dist2(ax, ay, bx, by) {
  const dx = ax - bx, dy = ay - by;
  return dx * dx + dy * dy;
}

export function comboMultiplier(combo) {
  return Math.min(8, 1 + Math.floor(combo / 8));
}

export class RNG {
  constructor(seed = null) {
    this.s = seed == null ? (Math.random() * 0x100000000) >>> 0 : (seed >>> 0) || 1;
  }
  random() {
    this.s = (Math.imul(this.s, 1664525) + 1013904223) >>> 0;
    return this.s / 0x100000000;
  }
  uniform(a, b) {
    return a + this.random() * (b - a);
  }
  randint(a, b) {
    return a + Math.floor(this.random() * (b - a + 1));
  }
  shuffle(arr) {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(this.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }
}

export class Input {
  constructor(move = [0, 0], aim = [ARENA_CX, ARENA_CY], firing = false, dash = false, purge = false) {
    this.move = move;
    this.aim = aim;
    this.firing = firing;
    this.dash = dash;
    this.purge = purge;
  }
}

export class Player {
  constructor() {
    this.x = ARENA_CX;
    this.y = ARENA_CY + 120;
    this.r = 13;
    this.base_speed = 290;
    this.speed_mult = 1;
    this.max_hp = 5;
    this.hp = 5;
    this.invuln = 0;
    this.dash_cd_max = 1.1;
    this.dash_cd = 0;
    this.dash_time = 0;
    this.dash_dx = 0;
    this.dash_dy = -1;
    this.fire_rate = 6.5;
    this.fire_cd = 0;
    this.damage = 1;
    this.bullet_speed = 780;
    this.multishot = 1;
    this.pierce = 0;
    this.bounce = 0;
    this.shield_max = 0;
    this.shield = 0;
    this.shield_timer = 0;
    this.shield_regen = 9;
    this.crit = 0.05;
    this.magnet = 95;
    this.drones = 0;
    this.purge_rate = 1;
    this.angle = -Math.PI / 2;
    this.levels = {};
    this.vx = 0;
    this.vy = 0;
  }
  get speed() { return this.base_speed * this.speed_mult; }
  get dashing() { return this.dash_time > 0; }
  get invulnerable() { return this.invuln > 0 || this.dash_time > 0; }
}

let NEXT_ENEMY_ID = 0;

export class Enemy {
  constructor(kind, x, y, hp_mult = 1, speed_mult = 1, level = 1) {
    const t = ENEMY_TYPES[kind];
    NEXT_ENEMY_ID += 1;
    this.id = NEXT_ENEMY_ID;
    this.kind = kind;
    this.x = x;
    this.y = y;
    this.vx = 0;
    this.vy = 0;
    this.r = t.r;
    this.maxhp = t.hp * hp_mult;
    this.speed = t.speed * speed_mult;
    this.score = t.score;
    this.color = t.color;
    this.level = level;
    if (kind === "boss") {
      this.maxhp = t.hp * (1 + 0.65 * (level - 1)) * (1 + 0.05 * (hp_mult - 1) * 10);
      this.score = t.score * level;
      this.name = BOSS_NAMES[(level - 1) % BOSS_NAMES.length];
    } else {
      this.name = t.nom;
    }
    this.hp = this.maxhp;
    this.flash = 0;
    this.state = kind === "boss" ? "idle" : "chase";
    this.timer = kind === "boss" ? 1.6 : 0.8 + Math.random() * 1.2;
    this.sub = 0;
    this.count = 0;
    this.spin = 0;
    this.cycle = 0;
    this.seed = Math.random() * 100;
    this.drone_cd = 0;
    this.dead = false;
    this.spawn_anim = 0.35;
    this.charge_dx = 0;
    this.charge_dy = 0;
    this.angle = 0;
  }
}

export class World {
  constructor(seed = null, start_wave = 1) {
    this.rng = new RNG(seed);
    this.player = new Player();
    this.enemies = [];
    this.pbullets = [];
    this.ebullets = [];
    this.pickups = [];
    this.particles = [];
    this.texts = [];
    this.rings = [];
    this.pending = [];
    this.events = [];
    this.shake = 0;
    this.hurt_flash = 0;
    this.time = 0;
    this.score = 0;
    this.combo = 0;
    this.combo_timer = 0;
    this.max_combo = 0;
    this.kills = 0;
    this.shots = 0;
    this.hits = 0;
    this.bosses_killed = 0;
    this.damage_taken = 0;
    this.purge_charge = 0;
    this.purges = 0;
    this.wave = 0;
    this.wave_queue = [];
    this.spawn_timer = 0;
    this.wave_state = "intro";
    this.state_timer = 0;
    this.banner = null;
    this.upgrade_ready = false;
    this.game_over = false;
    this.dead = false;
    this.dead_timer = 0;
    this.drone_angle = 0;
    this.boss = null;
    this.start_wave(start_wave);
  }

  emit(name) { this.events.push(name); }
  pop_events() {
    const ev = this.events;
    this.events = [];
    return ev;
  }
  get multiplier() { return comboMultiplier(this.combo); }
  get accuracy() { return this.shots ? this.hits / this.shots : 0; }

  set_banner(title, sub = "", duration = 2, color = [0, 240, 255]) {
    this.banner = { title, sub, t: duration, max: duration, color };
  }

  unlocked(n) {
    const kinds = [["ver", 5]];
    if (n >= 2) kinds.push(["forkbomb", 3]);
    if (n >= 3) kinds.push(["trojan", 2]);
    if (n >= 4) kinds.push(["spyware", 2]);
    if (n >= 6) kinds.push(["ransomware", 2]);
    return kinds;
  }

  pick_kind(n) {
    const kinds = this.unlocked(n);
    const tot = kinds.reduce((s, [, w]) => s + w, 0);
    let x = this.rng.uniform(0, tot);
    for (const [k, w] of kinds) {
      x -= w;
      if (x <= 0) return k;
    }
    return kinds[kinds.length - 1][0];
  }

  is_boss_wave(n) { return n % 5 === 0; }

  build_wave(n) {
    const q = [];
    if (this.is_boss_wave(n)) {
      q.push("boss");
      for (let i = 0; i < 4 + Math.floor(n / 2); i++) q.push(this.pick_kind(n));
    } else {
      const count = 8 + Math.floor(n * 3.2);
      for (let i = 0; i < count; i++) q.push(this.pick_kind(n));
    }
    return q;
  }

  start_wave(n) {
    this.wave = n;
    this.wave_queue = this.build_wave(n);
    this.wave_state = "intro";
    this.state_timer = 1.6;
    this.upgrade_ready = false;
    this.spawn_timer = 0.4;
    if (this.is_boss_wave(n)) {
      const lvl = Math.floor(n / 5);
      this.set_banner("VAGUE " + n, "ALERTE : " + BOSS_NAMES[(lvl - 1) % BOSS_NAMES.length] + " DÉTECTÉ", 2.2, C_BOSS);
      this.emit("boss_alert");
    } else {
      this.set_banner("VAGUE " + n, "Infection entrante — protège le noyau", 1.8);
      this.emit("wave_start");
    }
  }

  get hp_mult() { return 1 + 0.15 * (this.wave - 1); }
  get speed_mult() { return 1 + Math.min(0.4, 0.025 * (this.wave - 1)); }

  remaining() {
    return this.wave_queue.length + this.pending.length + this.enemies.filter((e) => !e.dead).length;
  }

  spawn_point(min_dist = 260) {
    const p = this.player;
    for (let i = 0; i < 40; i++) {
      const x = this.rng.uniform(ARENA_X0 + 40, ARENA_X1 - 40);
      const y = this.rng.uniform(ARENA_Y0 + 40, ARENA_Y1 - 40);
      if (dist2(x, y, p.x, p.y) > min_dist * min_dist) return [x, y];
    }
    const corners = [
      [ARENA_X0 + 60, ARENA_Y0 + 60], [ARENA_X1 - 60, ARENA_Y0 + 60],
      [ARENA_X0 + 60, ARENA_Y1 - 60], [ARENA_X1 - 60, ARENA_Y1 - 60],
    ];
    return corners.reduce((best, c) => dist2(c[0], c[1], p.x, p.y) > dist2(best[0], best[1], p.x, p.y) ? c : best);
  }

  queue_spawn(kind) {
    if (kind === "boss") {
      const x = ARENA_CX;
      const y = this.player.y > ARENA_CY ? ARENA_Y0 + 150 : ARENA_Y1 - 150;
      this.pending.push({ kind, x, y, t: 1.8, max: 1.8 });
    } else {
      const [x, y] = this.spawn_point();
      this.pending.push({ kind, x, y, t: 0.9, max: 0.9 });
    }
  }

  spawn_enemy(kind, x, y, level = null) {
    const lvl = level != null ? level : Math.max(1, Math.floor(this.wave / 5));
    const e = new Enemy(kind, x, y, this.hp_mult, this.speed_mult, lvl);
    this.enemies.push(e);
    if (kind === "boss") {
      this.boss = e;
      this.shake = Math.max(this.shake, 18);
      this.emit("boss_spawn");
    }
    return e;
  }

  update_waves(dt) {
    if (this.wave_state === "intro") {
      this.state_timer -= dt;
      if (this.state_timer <= 0) this.wave_state = "fight";
    } else if (this.wave_state === "fight") {
      this.spawn_timer -= dt;
      const alive = this.enemies.length + this.pending.length;
      if (this.wave_queue.length && this.spawn_timer <= 0 && alive < 60) {
        const group = this.rng.random() < 0.6 ? 1 : this.rng.randint(2, 3);
        const n = Math.min(group, this.wave_queue.length);
        for (let i = 0; i < n; i++) this.queue_spawn(this.wave_queue.shift());
        this.spawn_timer = Math.max(0.22, 0.95 - 0.045 * this.wave) * group;
      }
      if (!this.wave_queue.length && !this.pending.length && !this.enemies.length) {
        this.wave_state = "clear";
        this.state_timer = 1.5;
        this.set_banner("VAGUE " + this.wave + " NETTOYÉE", "Système stable — choisis un patch", 1.5, C_BIT);
        this.emit("wave_clear");
      }
    } else if (this.wave_state === "clear") {
      this.state_timer -= dt;
      if (this.state_timer <= 0) {
        this.wave_state = "upgrade";
        this.upgrade_ready = true;
      }
    }
    for (const s of this.pending.slice()) {
      s.t -= dt;
      if (s.t <= 0) {
        this.pending.splice(this.pending.indexOf(s), 1);
        this.spawn_enemy(s.kind, s.x, s.y);
        this.burst(s.x, s.y, ENEMY_TYPES[s.kind].color, 10, 160);
      }
    }
  }

  available_upgrades() {
    const p = this.player;
    return Object.keys(UPGRADES).filter((k) => (p.levels[k] || 0) < UPGRADES[k].max);
  }

  roll_upgrades(n = 3) {
    const avail = this.available_upgrades();
    this.rng.shuffle(avail);
    return avail.slice(0, n);
  }

  apply_upgrade(key) {
    const p = this.player;
    if (!(key in UPGRADES)) throw new Error("KeyError: " + key);
    const lvl = p.levels[key] || 0;
    if (lvl >= UPGRADES[key].max) return false;
    p.levels[key] = lvl + 1;
    if (key === "cadence") p.fire_rate *= 1.22;
    else if (key === "degats") p.damage *= 1.30;
    else if (key === "multitir") p.multishot += 1;
    else if (key === "perforation") p.pierce += 1;
    else if (key === "vitesse") p.speed_mult *= 1.12;
    else if (key === "integrite") { p.max_hp += 1; p.hp = p.max_hp; }
    else if (key === "dash") p.dash_cd_max *= 0.78;
    else if (key === "bouclier") {
      p.shield_max += 1;
      p.shield = p.shield_max;
      p.shield_regen = Math.max(4, p.shield_regen - 1.5);
    } else if (key === "ricochet") p.bounce += 1;
    else if (key === "drone") p.drones += 1;
    else if (key === "critique") p.crit += 0.10;
    else if (key === "aimant") p.magnet *= 1.6;
    else if (key === "purge") p.purge_rate *= 1.35;
    this.emit("upgrade");
    return true;
  }

  choose_upgrade(key) {
    this.apply_upgrade(key);
    this.start_wave(this.wave + 1);
  }

  burst(x, y, color, n, speed, life = 0.6, size = 3) {
    const rng = this.rng;
    for (let i = 0; i < n; i++) {
      const a = rng.uniform(0, Math.PI * 2);
      const s = rng.uniform(0.25, 1) * speed;
      this.particles.push([x, y, Math.cos(a) * s, Math.sin(a) * s, rng.uniform(0.5, 1) * life, life, color, rng.uniform(1.5, size)]);
    }
    if (this.particles.length > 1100) this.particles.splice(0, this.particles.length - 1100);
  }

  popup(x, y, text, color = [255, 255, 255], size = 0) {
    this.texts.push({ x, y, text, t: 0.9, max: 0.9, color, size });
    if (this.texts.length > 40) this.texts.shift();
  }

  ring(x, y, color, max_r, life = 0.45, width = 3) {
    this.rings.push({ x, y, color, r: 4, max_r, t: life, max: life, w: width });
  }

  fire() {
    const p = this.player;
    const n = p.multishot;
    const spread = 0.12;
    for (let i = 0; i < n; i++) {
      const a = p.angle + (i - (n - 1) / 2) * spread;
      const crit = this.rng.random() < p.crit;
      this.pbullets.push({
        x: p.x + Math.cos(a) * 16, y: p.y + Math.sin(a) * 16,
        vx: Math.cos(a) * p.bullet_speed, vy: Math.sin(a) * p.bullet_speed,
        dmg: p.damage * (crit ? 2.5 : 1), crit,
        pierce: p.pierce, bounce: p.bounce, hit: new Set(), life: 1.3,
      });
    }
    this.shots += n;
    this.emit("shoot");
  }

  try_dash(inp) {
    const p = this.player;
    if (p.dash_cd > 0 || p.dashing || this.dead) return false;
    let [mx, my] = inp.move;
    let m = Math.hypot(mx, my);
    if (m < 0.1) {
      mx = Math.cos(p.angle);
      my = Math.sin(p.angle);
      m = 1;
    }
    p.dash_dx = mx / m;
    p.dash_dy = my / m;
    p.dash_time = 0.17;
    p.dash_cd = p.dash_cd_max;
    this.ring(p.x, p.y, C_PLAYER, 46, 0.25, 2);
    this.emit("dash");
    return true;
  }

  try_purge() {
    const p = this.player;
    if (this.purge_charge < 1 || this.dead) return false;
    this.purge_charge = 0;
    this.purges += 1;
    const radius = 380;
    for (const e of this.enemies.slice()) {
      if (dist2(e.x, e.y, p.x, p.y) < (radius + e.r) ** 2) {
        this.damage_enemy(e, e.kind === "boss" ? 40 : 12 * this.hp_mult, false);
      }
    }
    this.purge_charge = 0;
    for (const b of this.ebullets) this.burst(b.x, b.y, C_EBULLET, 2, 80, 0.3);
    this.ebullets = [];
    this.ring(p.x, p.y, [255, 255, 255], radius, 0.6, 6);
    this.ring(p.x, p.y, C_PLAYER, radius * 0.7, 0.5, 3);
    this.shake = Math.max(this.shake, 22);
    this.emit("purge");
    return true;
  }

  hurt() {
    const p = this.player;
    if (p.invulnerable || this.dead) return false;
    if (p.shield > 0) {
      p.shield -= 1;
      p.shield_timer = p.shield_regen;
      p.invuln = 0.6;
      this.ring(p.x, p.y, [80, 160, 255], 60, 0.35, 4);
      this.emit("shield");
      return true;
    }
    p.hp -= 1;
    this.damage_taken += 1;
    p.invuln = 1.1;
    if (this.combo >= 8) this.popup(p.x, p.y - 30, "COMBO PERDU", [255, 90, 90]);
    this.combo = 0;
    this.combo_timer = 0;
    this.shake = Math.max(this.shake, 15);
    this.hurt_flash = 0.35;
    this.burst(p.x, p.y, [255, 80, 80], 26, 300);
    for (const e of this.enemies) {
      if (e.kind !== "boss" && dist2(e.x, e.y, p.x, p.y) < 140 * 140) {
        const d = Math.hypot(e.x - p.x, e.y - p.y) || 1;
        e.vx += (e.x - p.x) / d * 420;
        e.vy += (e.y - p.y) / d * 420;
      }
    }
    this.emit("hurt");
    if (p.hp <= 0) {
      this.dead = true;
      this.dead_timer = 1.6;
      this.burst(p.x, p.y, C_PLAYER, 90, 520, 1.2, 4);
      this.ring(p.x, p.y, C_PLAYER, 260, 0.9, 5);
      this.shake = 30;
      this.emit("gameover");
    }
    return true;
  }

  update_player(dt, inp) {
    const p = this.player;
    if (this.dead) return;
    const [ax, ay] = inp.aim;
    if (ax !== p.x || ay !== p.y) p.angle = Math.atan2(ay - p.y, ax - p.x);
    p.invuln = Math.max(0, p.invuln - dt);
    p.dash_cd = Math.max(0, p.dash_cd - dt);
    if (p.shield < p.shield_max) {
      p.shield_timer -= dt;
      if (p.shield_timer <= 0) {
        p.shield += 1;
        p.shield_timer = p.shield_regen;
        this.emit("shield_up");
      }
    }
    if (inp.dash) this.try_dash(inp);
    if (inp.purge) this.try_purge();
    let [mx, my] = inp.move;
    const m = Math.hypot(mx, my);
    if (m > 1) { mx /= m; my /= m; }
    let vx, vy;
    if (p.dashing) {
      p.dash_time -= dt;
      vx = p.dash_dx * p.speed * 3.4;
      vy = p.dash_dy * p.speed * 3.4;
      if (this.rng.random() < 0.9) {
        this.particles.push([p.x, p.y, -vx * 0.05, -vy * 0.05, 0.3, 0.3, C_PLAYER, 3.5]);
      }
    } else {
      const k = Math.min(1, dt * 18);
      vx = p.vx + (mx * p.speed - p.vx) * k;
      vy = p.vy + (my * p.speed - p.vy) * k;
    }
    p.vx = vx; p.vy = vy;
    p.x = clamp(p.x + vx * dt, ARENA_X0 + p.r, ARENA_X1 - p.r);
    p.y = clamp(p.y + vy * dt, ARENA_Y0 + p.r, ARENA_Y1 - p.r);
    p.fire_cd -= dt;
    if (inp.firing && p.fire_cd <= 0) {
      this.fire();
      p.fire_cd = Math.max(p.fire_cd, -0.05) + 1 / p.fire_rate;
    }
    if (p.fire_cd < 0 && !inp.firing) p.fire_cd = 0;
    if (p.drones) {
      this.drone_angle += dt * 3;
      for (const [dx, dy] of this.drone_positions()) {
        for (const e of this.enemies) {
          if (e.drone_cd <= 0 && dist2(dx, dy, e.x, e.y) < (12 + e.r) ** 2) {
            e.drone_cd = 0.25;
            this.damage_enemy(e, 1.5 * p.damage, false);
          }
        }
        for (let i = this.ebullets.length - 1; i >= 0; i--) {
          const b = this.ebullets[i];
          if (dist2(dx, dy, b.x, b.y) < (12 + b.r) ** 2) {
            this.ebullets.splice(i, 1);
            this.burst(b.x, b.y, C_EBULLET, 4, 90, 0.3);
          }
        }
      }
    }
  }

  drone_positions() {
    const p = this.player;
    const out = [];
    for (let i = 0; i < p.drones; i++) {
      const a = this.drone_angle + i * (Math.PI * 2) / p.drones;
      out.push([p.x + Math.cos(a) * 62, p.y + Math.sin(a) * 62]);
    }
    return out;
  }

  damage_enemy(e, dmg, crit) {
    if (e.dead) return;
    e.hp -= dmg;
    e.flash = 0.08;
    if (crit) this.popup(e.x, e.y - e.r - 8, "CRIT", [255, 230, 80]);
    if (e.hp <= 0) this.kill_enemy(e);
    else this.emit("hit");
  }

  kill_enemy(e) {
    e.dead = true;
    this.kills += 1;
    this.combo += 1;
    this.combo_timer = COMBO_WINDOW;
    this.max_combo = Math.max(this.max_combo, this.combo);
    const mult = this.multiplier;
    const pts = e.score * mult;
    this.score += pts;
    const big = e.kind === "trojan" || e.kind === "boss";
    this.popup(e.x, e.y, mult === 1 ? "+" + pts : "+" + pts + " ×" + mult,
      mult === 1 ? [255, 255, 255] : [255, 220, 90], big ? 1 : 0);
    this.burst(e.x, e.y, e.color, 18 + e.r, 120 + e.r * 9, 0.7, 4);
    this.burst(e.x, e.y, [255, 255, 255], 6, 200, 0.3, 2);
    this.ring(e.x, e.y, e.color, e.r * 3.2, 0.4, 3);
    this.shake = Math.max(this.shake, 4 + e.r * 0.25);
    this.purge_charge = Math.min(1, this.purge_charge + (e.kind === "boss" ? 0.5 : 0.03) * this.player.purge_rate);
    this.emit(big ? "explode_big" : "explode");
    if (mult > 1 && this.combo % 8 === 0) this.emit("combo");
    const nbits = e.kind === "boss" ? 6 : (e.r < 12 ? 1 : e.r < 18 ? 2 : 3);
    for (let i = 0; i < nbits; i++) {
      const a = this.rng.uniform(0, Math.PI * 2);
      const s = this.rng.uniform(60, 180);
      this.pickups.push({ kind: "bit", x: e.x, y: e.y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, t: 12 });
    }
    const heal_chance = e.kind === "boss" ? 1 : (e.kind === "trojan" ? 0.06 : 0.025);
    if (this.rng.random() < heal_chance) {
      this.pickups.push({ kind: "patch", x: e.x, y: e.y, vx: 0, vy: 0, t: 14 });
    }
    if (e.kind === "forkbomb") {
      for (let i = 0; i < 2; i++) {
        const a = this.rng.uniform(0, Math.PI * 2);
        const m = this.spawn_enemy("fork_mini", e.x + Math.cos(a) * 10, e.y + Math.sin(a) * 10);
        m.vx = Math.cos(a) * 260;
        m.vy = Math.sin(a) * 260;
        m.spawn_anim = 0;
      }
    } else if (e.kind === "trojan") {
      for (let i = 0; i < 3; i++) {
        const a = i * (Math.PI * 2) / 3 + this.rng.uniform(0, 1);
        const w = this.spawn_enemy("ver", e.x + Math.cos(a) * 14, e.y + Math.sin(a) * 14);
        w.maxhp = w.hp = 1 * this.hp_mult;
        w.vx = Math.cos(a) * 240;
        w.vy = Math.sin(a) * 240;
        w.spawn_anim = 0;
      }
    } else if (e.kind === "boss") {
      this.bosses_killed += 1;
      this.boss = null;
      this.burst(e.x, e.y, [255, 255, 255], 80, 700, 1.4, 5);
      this.ring(e.x, e.y, C_BOSS, 520, 1, 8);
      this.shake = 34;
      for (const b of this.ebullets) this.burst(b.x, b.y, C_EBULLET, 2, 60, 0.3);
      this.ebullets = [];
      this.set_banner(e.name + " ÉLIMINÉ", "+" + pts + " points", 2, [255, 230, 80]);
      this.emit("boss_down");
    }
  }

  enemy_shoot(e, angle, speed = 260, r = 6) {
    this.ebullets.push({
      x: e.x + Math.cos(angle) * e.r, y: e.y + Math.sin(angle) * e.r,
      vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, r, life: 6,
    });
  }

  update_enemy(e, dt) {
    const p = this.player;
    const dx = p.x - e.x, dy = p.y - e.y;
    const d = Math.hypot(dx, dy) || 1e-6;
    const ux = dx / d, uy = dy / d;
    const k = e.kind;
    e.flash = Math.max(0, e.flash - dt);
    e.drone_cd = Math.max(0, e.drone_cd - dt);
    if (e.spawn_anim > 0) e.spawn_anim -= dt;
    let tvx = 0, tvy = 0, steer = 5;
    if (this.dead) {
      tvx = -ux * e.speed * 0.3;
      tvy = -uy * e.speed * 0.3;
    } else if (k === "ver" || k === "fork_mini") {
      const wob = Math.sin(this.time * 5 + e.seed) * 0.6;
      const c = Math.cos(wob), s = Math.sin(wob);
      tvx = (ux * c - uy * s) * e.speed;
      tvy = (ux * s + uy * c) * e.speed;
    } else if (k === "trojan" || k === "forkbomb") {
      tvx = ux * e.speed;
      tvy = uy * e.speed;
    } else if (k === "spyware") {
      let f = 0;
      if (d > 330) f = 1;
      else if (d < 230) f = -1;
      const side = Math.sin(this.time * 0.7 + e.seed) > 0 ? 1 : -1;
      tvx = ux * e.speed * f - uy * e.speed * 0.6 * side;
      tvy = uy * e.speed * f + ux * e.speed * 0.6 * side;
      e.timer -= dt;
      if (e.timer <= 0 && d < 650) {
        this.enemy_shoot(e, Math.atan2(dy, dx), 250 + 6 * this.wave);
        e.timer = Math.max(1, 2 - 0.04 * this.wave) + this.rng.uniform(0, 0.6);
        this.emit("enemy_shoot");
      }
    } else if (k === "ransomware") {
      if (e.state === "chase") {
        tvx = ux * e.speed; tvy = uy * e.speed;
        e.timer -= dt;
        if (e.timer <= 0 && d < 380) { e.state = "aim"; e.timer = 0.65; }
      } else if (e.state === "aim") {
        steer = 10;
        e.charge_dx = ux; e.charge_dy = uy;
        e.timer -= dt;
        if (e.timer <= 0) { e.state = "charge"; e.timer = 0.55; this.emit("charge"); }
      } else if (e.state === "charge") {
        steer = 30;
        tvx = e.charge_dx * 640; tvy = e.charge_dy * 640;
        e.timer -= dt;
        if (e.timer <= 0) { e.state = "recover"; e.timer = 0.7; }
      } else {
        e.timer -= dt;
        if (e.timer <= 0) { e.state = "chase"; e.timer = this.rng.uniform(1, 2.2); }
      }
    } else if (k === "boss") {
      [tvx, tvy, steer] = this.update_boss(e, dt, ux, uy, d);
    }
    const kk = Math.min(1, dt * steer);
    e.vx += (tvx - e.vx) * kk;
    e.vy += (tvy - e.vy) * kk;
    e.x = clamp(e.x + e.vx * dt, ARENA_X0 + e.r, ARENA_X1 - e.r);
    e.y = clamp(e.y + e.vy * dt, ARENA_Y0 + e.r, ARENA_Y1 - e.r);
    e.angle += dt * (k !== "boss" ? 2 : 0.6);
  }

  update_boss(e, dt, ux, uy, d) {
    const rage = e.hp < e.maxhp * 0.5 ? 1.4 : 1;
    const lvl = e.level;
    e.timer -= dt * rage;
    let tvx = ux * e.speed * 0.7, tvy = uy * e.speed * 0.7, steer = 3;
    const bs = 200 * (1 + 0.1 * (lvl - 1));
    if (e.state === "idle") {
      if (e.timer <= 0) {
        const patterns = ["ring", "spiral", "summon", "charge_aim"];
        e.state = patterns[e.cycle % patterns.length];
        e.cycle += 1;
        if (e.state === "ring") {
          e.count = 3 + (rage > 1 ? 1 : 0);
          e.sub = 0.2;
        } else if (e.state === "spiral") {
          e.timer = 2.6;
          e.sub = 0;
        } else if (e.state === "charge_aim") {
          e.timer = 0.8;
          this.emit("charge");
        }
      }
    } else if (e.state === "ring") {
      tvx *= 0.4; tvy *= 0.4;
      e.sub -= dt * rage;
      if (e.sub <= 0) {
        const n = 16 + 4 * lvl;
        const off = e.spin;
        e.spin += Math.PI / n;
        for (let i = 0; i < n; i++) this.enemy_shoot(e, off + i * (Math.PI * 2) / n, bs, 7);
        this.emit("boss_shoot");
        e.count -= 1;
        e.sub = 0.75;
        if (e.count <= 0) { e.state = "idle"; e.timer = 1.3; }
      }
    } else if (e.state === "spiral") {
      tvx = tvy = 0;
      e.sub -= dt * rage;
      if (e.sub <= 0) {
        const arms = 2 + lvl;
        for (let i = 0; i < arms; i++) this.enemy_shoot(e, e.spin + i * (Math.PI * 2) / arms, bs * 0.9, 6);
        e.spin += 0.21;
        e.sub = 0.075;
        if (this.rng.random() < 0.3) this.emit("enemy_shoot");
      }
      if (e.timer <= 0) { e.state = "idle"; e.timer = 1.2; }
    } else if (e.state === "summon") {
      const n = 3 + lvl;
      for (let i = 0; i < n; i++) {
        const a = i * (Math.PI * 2) / n;
        const w = this.spawn_enemy("ver", e.x + Math.cos(a) * (e.r + 20), e.y + Math.sin(a) * (e.r + 20));
        w.vx = Math.cos(a) * 300;
        w.vy = Math.sin(a) * 300;
      }
      this.ring(e.x, e.y, C_WORM, 150, 0.5, 4);
      this.emit("summon");
      e.state = "idle";
      e.timer = 1.4;
    } else if (e.state === "charge_aim") {
      tvx = tvy = 0;
      steer = 8;
      e.charge_dx = ux; e.charge_dy = uy;
      if (e.timer <= 0) {
        e.state = "charge";
        e.timer = 0.75;
        this.shake = Math.max(this.shake, 8);
      }
    } else if (e.state === "charge") {
      tvx = e.charge_dx * 560;
      tvy = e.charge_dy * 560;
      steer = 20;
      if (e.timer <= 0) { e.state = "idle"; e.timer = 1.3; }
    }
    return [tvx, tvy, steer];
  }

  separate() {
    const es = this.enemies.filter((e) => e.kind !== "boss");
    const n = es.length;
    for (let i = 0; i < n; i++) {
      const a = es[i];
      for (let j = i + 1; j < n; j++) {
        const b = es[j];
        const dx = b.x - a.x, dy = b.y - a.y;
        const rr = a.r + b.r;
        const d2 = dx * dx + dy * dy;
        if (d2 > 0 && d2 < rr * rr) {
          const d = Math.sqrt(d2);
          const push = (rr - d) * 0.5 / d;
          a.x -= dx * push; a.y -= dy * push;
          b.x += dx * push; b.y += dy * push;
        }
      }
    }
  }

  update(dt, inp = null) {
    if (!inp) inp = new Input();
    dt = Math.min(dt, 1 / 30);
    if (this.wave_state === "upgrade") return;
    this.time += dt;
    const p = this.player;
    this.shake *= Math.exp(-dt * 9);
    if (this.shake < 0.2) this.shake = 0;
    this.hurt_flash = Math.max(0, this.hurt_flash - dt);
    if (this.banner) {
      this.banner.t -= dt;
      if (this.banner.t <= 0) this.banner = null;
    }
    if (this.combo_timer > 0) {
      this.combo_timer -= dt;
      if (this.combo_timer <= 0) this.combo = 0;
    }
    this.update_player(dt, inp);
    if (!this.dead) this.update_waves(dt);
    for (const e of this.enemies) this.update_enemy(e, dt);
    this.separate();

    for (const b of this.pbullets) {
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.life -= dt;
      const out_x = b.x < ARENA_X0 || b.x > ARENA_X1;
      const out_y = b.y < ARENA_Y0 || b.y > ARENA_Y1;
      if (out_x || out_y) {
        if (b.bounce > 0) {
          b.bounce -= 1;
          if (out_x) b.vx = -b.vx;
          if (out_y) b.vy = -b.vy;
          b.x = clamp(b.x, ARENA_X0, ARENA_X1);
          b.y = clamp(b.y, ARENA_Y0, ARENA_Y1);
          b.hit.clear();
        } else {
          b.life = 0;
          this.burst(clamp(b.x, ARENA_X0, ARENA_X1), clamp(b.y, ARENA_Y0, ARENA_Y1), [120, 220, 255], 3, 90, 0.25, 2);
          continue;
        }
      }
      for (const e of this.enemies) {
        if (e.dead || b.hit.has(e.id)) continue;
        const rr = e.r + 5;
        if (dist2(b.x, b.y, e.x, e.y) < rr * rr) {
          b.hit.add(e.id);
          this.hits += 1;
          this.damage_enemy(e, b.dmg, b.crit);
          this.burst(b.x, b.y, e.color, 4, 140, 0.25, 2);
          if (b.pierce > 0) b.pierce -= 1;
          else { b.life = 0; break; }
        }
      }
    }
    this.pbullets = this.pbullets.filter((b) => b.life > 0);

    for (const b of this.ebullets) {
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.life -= dt;
      if (!(ARENA_X0 - 10 < b.x && b.x < ARENA_X1 + 10 && ARENA_Y0 - 10 < b.y && b.y < ARENA_Y1 + 10)) {
        b.life = 0;
        continue;
      }
      if (!this.dead && dist2(b.x, b.y, p.x, p.y) < (b.r + p.r - 4) ** 2) {
        if (!p.invulnerable) {
          b.life = 0;
          this.hurt();
        }
      }
    }
    this.ebullets = this.ebullets.filter((b) => b.life > 0);

    if (!this.dead && !p.invulnerable) {
      for (const e of this.enemies) {
        if (!e.dead && e.spawn_anim <= 0.1 && dist2(e.x, e.y, p.x, p.y) < (e.r + p.r - 3) ** 2) {
          this.hurt();
          break;
        }
      }
    }
    this.enemies = this.enemies.filter((e) => !e.dead);

    const collect_all = this.wave_state === "clear";
    for (const it of this.pickups) {
      it.t -= dt;
      const d = Math.hypot(p.x - it.x, p.y - it.y) || 1e-6;
      if (!this.dead && (d < p.magnet || collect_all)) {
        const pull = collect_all ? 900 : 520;
        it.vx += (p.x - it.x) / d * pull * dt * 4;
        it.vy += (p.y - it.y) / d * pull * dt * 4;
        const sp = Math.hypot(it.vx, it.vy);
        if (sp > pull) { it.vx *= pull / sp; it.vy *= pull / sp; }
      } else {
        it.vx *= Math.exp(-dt * 4);
        it.vy *= Math.exp(-dt * 4);
      }
      it.x = clamp(it.x + it.vx * dt, ARENA_X0 + 6, ARENA_X1 - 6);
      it.y = clamp(it.y + it.vy * dt, ARENA_Y0 + 6, ARENA_Y1 - 6);
      if (!this.dead && d < p.r + 10) {
        it.t = 0;
        if (it.kind === "bit") {
          this.score += 5 * this.multiplier;
          this.purge_charge = Math.min(1, this.purge_charge + 0.008 * p.purge_rate);
          this.emit("pickup");
        } else {
          if (p.hp < p.max_hp) {
            p.hp += 1;
            this.popup(p.x, p.y - 26, "+1 INTÉGRITÉ", C_BIT);
          } else {
            this.score += 250;
            this.popup(p.x, p.y - 26, "+250", C_BIT);
          }
          this.emit("heal");
        }
      }
    }
    this.pickups = this.pickups.filter((it) => it.t > 0);

    const f = Math.exp(-dt * 3.5);
    for (const q of this.particles) {
      q[0] += q[2] * dt;
      q[1] += q[3] * dt;
      q[2] *= f;
      q[3] *= f;
      q[4] -= dt;
    }
    this.particles = this.particles.filter((q) => q[4] > 0);
    for (const t of this.texts) {
      t.t -= dt;
      t.y -= 40 * dt;
    }
    this.texts = this.texts.filter((t) => t.t > 0);
    for (const r of this.rings) {
      r.t -= dt;
      r.r = r.max_r * (1 - (r.t / r.max) ** 2);
    }
    this.rings = this.rings.filter((r) => r.t > 0);

    if (this.dead) {
      this.dead_timer -= dt;
      if (this.dead_timer <= 0) this.game_over = true;
    }
  }
}

export function quietWorld(opts = {}) {
  const w = new World(opts.seed ?? 1, opts.start_wave ?? 1);
  w.wave_queue = [];
  w.wave_state = "fight";
  w.pending = [];
  return w;
}
