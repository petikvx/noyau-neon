/** Rendu néon / CRT : arène, entités, HUD et écrans. */

import * as controls from "./controls.js";
import {
  ARENA_X0, ARENA_Y0, ARENA_X1, ARENA_Y1, ARENA_CX, ARENA_CY, UPGRADES,
  ENEMY_TYPES, C_PLAYER, C_EBULLET, C_BIT, C_BOSS, C_WORM,
} from "./world.js";

export const W = 1280, H = 720;
const CYAN = [0, 240, 255];
const MAGENTA = [255, 60, 200];
const YELLOW = [255, 225, 80];
const WHITE = [240, 245, 255];
const GREY = [140, 150, 180];
const DIM = [90, 95, 130];
const RED = [255, 70, 90];
const BG_TOP = [8, 4, 24];
const BG_BOT = [20, 6, 38];

function rgb(c, a = 1) {
  return a >= 1 ? `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})` : `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
}
function scaleC(c, k) {
  return [Math.max(0, Math.min(255, c[0] * k)), Math.max(0, Math.min(255, c[1] * k)), Math.max(0, Math.min(255, c[2] * k))];
}
function lerpC(a, b, t) {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}
export function fmtInt(n) {
  return String(Math.trunc(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f");
}
export function fmtTime(s) {
  s = Math.trunc(s);
  return `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`;
}
function regularPoly(cx, cy, r, n, rot = 0) {
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = rot + i * Math.PI * 2 / n;
    pts.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]);
  }
  return pts;
}

export class Renderer {
  constructor(canvas) {
    this.viewCanvas = canvas;
    this.viewCtx = canvas.getContext("2d");
    this.canvas = document.createElement("canvas");
    this.canvas.width = W;
    this.canvas.height = H;
    this.ctx = this.canvas.getContext("2d");
    this.frame = document.createElement("canvas");
    this.frame.width = W;
    this.frame.height = H;
    this.fctx = this.frame.getContext("2d");
    this.view = { scale: 1, dx: 0, dy: 0 };
    this.t = 0;
    this.fontsReady = false;
    this.bg = null;
    this.titleBg = null;
    this.scan = null;
    this.vignette = null;
    this.packets = Array.from({ length: 16 }, () => [Math.random() < 0.5 ? 0 : 1, Math.floor(Math.random() * 31), Math.random(), 0.08 + Math.random() * 0.14]);
    this.stars = Array.from({ length: 90 }, () => [Math.random() * W, Math.random() * 380, Math.random()]);
    this.rain = Array.from({ length: 26 }, () => [Math.floor(Math.random() * (W / 22)) * 22, -400 + Math.random() * 800, 40 + Math.random() * 70]);
    this.mountains = this._mountains();
  }

  async loadFonts() {
    const faces = [
      ["Orbitron", "fonts/Orbitron.ttf", "700"],
      ["Chakra Petch", "fonts/ChakraPetch-Bold.ttf", "700"],
      ["Chakra Petch", "fonts/ChakraPetch-SemiBold.ttf", "600"],
      ["Chakra Petch", "fonts/ChakraPetch-Medium.ttf", "500"],
      ["VT323", "fonts/VT323-Regular.ttf", "400"],
      ["DejaVu Sans", "fonts/DejaVuSans-Bold.ttf", "700"],
    ];
    await Promise.all(faces.map(async ([family, url, weight]) => {
      const face = new FontFace(family, `url(${url})`, { weight });
      await face.load();
      document.fonts.add(face);
    }));
    this.fontsReady = true;
    this.bg = this._makeArenaBg();
    this.titleBg = this._makeTitleBg();
    this.scan = this._makeScanlines();
    this.vignette = this._makeVignette();
  }

  font(kind, size) {
    if (kind === "title") return `700 ${size}px Orbitron, sans-serif`;
    if (kind === "hud") return `700 ${size}px Orbitron, sans-serif`;
    if (kind === "menu") return `700 ${size}px "Chakra Petch", sans-serif`;
    if (kind === "ui") return `600 ${size}px "Chakra Petch", sans-serif`;
    if (kind === "small") return `500 ${size}px "Chakra Petch", sans-serif`;
    if (kind === "tiny") return `600 ${size}px "Chakra Petch", sans-serif`;
    if (kind === "term") return `400 ${size}px VT323, monospace`;
    if (kind === "sym") return `700 ${size}px "DejaVu Sans", sans-serif`;
    return `600 ${size}px "Chakra Petch", sans-serif`;
  }

  measure(text, font) {
    this.ctx.font = font;
    return this.ctx.measureText(text).width;
  }

  text(text, font, color, x, y, anchor = "center", glow = 0, alpha = 1) {
    const ctx = this.ctx;
    ctx.save();
    ctx.font = font;
    ctx.textAlign = anchor === "topleft" || anchor === "midleft" ? "left"
      : anchor === "topright" || anchor === "midright" ? "right" : "center";
    ctx.textBaseline = anchor.startsWith("top") || anchor === "midtop" ? "top" : "middle";
    if (anchor === "bottomright") { ctx.textAlign = "right"; ctx.textBaseline = "bottom"; }
    if (anchor === "bottomleft") { ctx.textAlign = "left"; ctx.textBaseline = "bottom"; }
    ctx.globalAlpha = alpha;
    if (glow > 0) {
      ctx.shadowColor = rgb(color, 0.9);
      ctx.shadowBlur = 10 + glow * 16;
      ctx.fillStyle = rgb(color);
      ctx.fillText(text, x, y);
      if (glow > 0.9) ctx.fillText(text, x, y);
    }
    ctx.shadowBlur = 0;
    ctx.fillStyle = rgb(color);
    ctx.fillText(text, x, y);
    ctx.restore();
    const w = this.measure(text, font);
    return { x, y, w };
  }

  wrap(text, font, width) {
    const words = text.split(" ").filter(Boolean);
    const lines = [];
    let cur = "";
    for (const w of words) {
      const test = (cur + " " + w).trim();
      if (this.measure(test, font) <= width) cur = test;
      else {
        if (cur) lines.push(cur);
        cur = w;
      }
    }
    if (cur) lines.push(cur);
    return lines;
  }

  glow(x, y, color, radius) {
    const ctx = this.ctx;
    const g = ctx.createRadialGradient(x, y, 0, x, y, radius);
    g.addColorStop(0, rgb(color, 0.55));
    g.addColorStop(0.45, rgb(color, 0.18));
    g.addColorStop(1, rgb(color, 0));
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  }

  poly(pts, fill, stroke, width = 2) {
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(); }
  }

  roundRect(x, y, w, h, r, fill, stroke, sw = 2) {
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = sw; ctx.stroke(); }
  }

  panel(x, y, w, h, border = CYAN, alpha = 0.8, sw = 2, fill = [10, 6, 28]) {
    this.roundRect(x - 3, y - 3, w + 6, h + 6, 10, null, rgb(scaleC(border, 0.35)), 1);
    this.roundRect(x, y, w, h, 8, rgb(fill, alpha), rgb(border), sw);
  }

  _mountains() {
    const hz = 455;
    const pts = [[0, hz]];
    let seed = 3;
    const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
    let x = 0;
    while (x < W) {
      x += 40 + Math.floor(rnd() * 70);
      const dist = Math.abs(x - 640) / 640;
      const hgt = (10 + rnd() * 60) * (0.25 + dist);
      pts.push([x, hz - hgt]);
    }
    pts.push([W, hz]);
    return pts;
  }

  _makeArenaBg() {
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const ctx = c.getContext("2d");
    for (let y = 0; y < H; y++) {
      ctx.fillStyle = rgb(lerpC(BG_TOP, BG_BOT, y / H));
      ctx.fillRect(0, y, W, 1);
    }
    ctx.globalCompositeOperation = "lighter";
    for (let x = ARENA_X0; x <= ARENA_X1; x += 40) {
      ctx.strokeStyle = rgb((x - ARENA_X0) % 160 ? [40, 20, 80] : [60, 30, 120]);
      ctx.beginPath(); ctx.moveTo(x, ARENA_Y0); ctx.lineTo(x, ARENA_Y1); ctx.stroke();
    }
    for (let y = ARENA_Y0; y <= ARENA_Y1; y += 40) {
      ctx.strokeStyle = rgb((y - ARENA_Y0) % 160 ? [40, 20, 80] : [60, 30, 120]);
      ctx.beginPath(); ctx.moveTo(ARENA_X0, y); ctx.lineTo(ARENA_X1, y); ctx.stroke();
    }
    ctx.globalCompositeOperation = "source-over";
    ctx.strokeStyle = rgb([40, 10, 70]); ctx.lineWidth = 4;
    ctx.strokeRect(ARENA_X0 - 7, ARENA_Y0 - 7, ARENA_X1 - ARENA_X0 + 14, ARENA_Y1 - ARENA_Y0 + 14);
    ctx.strokeStyle = rgb([90, 30, 160]); ctx.lineWidth = 2;
    ctx.strokeRect(ARENA_X0 - 3, ARENA_Y0 - 3, ARENA_X1 - ARENA_X0 + 6, ARENA_Y1 - ARENA_Y0 + 6);
    ctx.strokeStyle = rgb(CYAN); ctx.lineWidth = 2;
    ctx.strokeRect(ARENA_X0, ARENA_Y0, ARENA_X1 - ARENA_X0, ARENA_Y1 - ARENA_Y0);
    ctx.strokeStyle = rgb(MAGENTA); ctx.lineWidth = 4;
    const corners = [[ARENA_X0, ARENA_Y0, 1, 1], [ARENA_X1, ARENA_Y0, -1, 1], [ARENA_X0, ARENA_Y1, 1, -1], [ARENA_X1, ARENA_Y1, -1, -1]];
    for (const [cx, cy, dx, dy] of corners) {
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + 40 * dx, cy); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx, cy + 40 * dy); ctx.stroke();
    }
    ctx.font = this.font("term", 20);
    ctx.fillStyle = rgb([55, 40, 100]);
    const deco = ["0x7FFE:KERNEL_SPACE", "IRQ 0x21 OK", "PID 1 /sbin/init", "sched: RT throttling",
      "fw: drop SRC=10.6.6.6", "mm: page fault @0xDEAD"];
    deco.forEach((line, i) => {
      const tw = ctx.measureText(line).width;
      const x = i % 2 === 0 ? ARENA_X0 + 14 : ARENA_X1 - 14 - tw;
      const y = ARENA_Y0 + 12 + Math.floor(i / 2) * 200 + (i % 2 === 0 ? 0 : 100);
      ctx.fillText(line, x, y + 16);
    });
    return c;
  }

  _makeTitleBg() {
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const ctx = c.getContext("2d");
    const hz = 455;
    for (let y = 0; y < H; y++) {
      const col = y < hz ? lerpC([6, 2, 22], [70, 10, 80], (y / hz) ** 1.6)
        : lerpC([30, 4, 50], [6, 2, 18], (y - hz) / (H - hz));
      ctx.fillStyle = rgb(col);
      ctx.fillRect(0, y, W, 1);
    }
    const sun = document.createElement("canvas");
    sun.width = 360; sun.height = 360;
    const sctx = sun.getContext("2d");
    for (let y = 0; y < 360; y++) {
      const col = lerpC([255, 230, 90], [255, 40, 150], y / 360);
      const half = Math.sqrt(Math.max(0, 180 ** 2 - (y - 180) ** 2));
      if (y > 170 && Math.floor((y - 170) / 9) % 3 === 0 && y < 350) continue;
      sctx.fillStyle = rgb(col);
      sctx.fillRect(180 - half, y, half * 2, 1);
    }
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const g = ctx.createRadialGradient(640, hz - 170, 0, 640, hz - 170, 260);
    g.addColorStop(0, "rgba(120,20,90,0.55)");
    g.addColorStop(1, "rgba(120,20,90,0)");
    ctx.fillStyle = g;
    ctx.fillRect(640 - 260, hz - 170 - 260, 520, 520);
    ctx.restore();
    ctx.drawImage(sun, 0, 0, 360, 270, 640 - 180, hz - 230, 360, 270);
    ctx.fillStyle = rgb([14, 4, 30]);
    ctx.beginPath();
    ctx.moveTo(this.mountains[0][0], this.mountains[0][1]);
    for (const p of this.mountains) ctx.lineTo(p[0], p[1]);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = rgb([200, 40, 220]);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(this.mountains[0][0], this.mountains[0][1]);
    for (const p of this.mountains) ctx.lineTo(p[0], p[1]);
    ctx.stroke();
    return c;
  }

  _makeScanlines() {
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "rgba(0,0,0,0.20)";
    for (let y = 0; y < H; y += 3) ctx.fillRect(0, y, W, 1);
    return c;
  }

  _makeVignette() {
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const ctx = c.getContext("2d");
    const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.42, W / 2, H / 2, H * 0.92);
    g.addColorStop(0, "rgba(0,0,0,0)");
    g.addColorStop(1, "rgba(0,0,0,0.28)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
    return c;
  }

  resizeView() {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const sw = window.innerWidth, sh = window.innerHeight;
    this.viewCanvas.width = Math.floor(sw * dpr);
    this.viewCanvas.height = Math.floor(sh * dpr);
    this.viewCanvas.style.width = sw + "px";
    this.viewCanvas.style.height = sh + "px";
    const scale = Math.min(sw / W, sh / H);
    const dw = W * scale, dh = H * scale;
    const dx = (sw - dw) / 2, dy = (sh - dh) / 2;
    this.view = { scale, dx, dy, dpr };
  }

  toLogical(clientX, clientY) {
    const rect = this.viewCanvas.getBoundingClientRect();
    const x = clientX - rect.left, y = clientY - rect.top;
    return [(x - this.view.dx) / this.view.scale, (y - this.view.dy) / this.view.scale];
  }

  present(shake = 0, crt = true, hurt = 0) {
    const f = this.fctx;
    f.fillStyle = "#000";
    f.fillRect(0, 0, W, H);
    let ox = 0, oy = 0;
    if (shake > 0.5) {
      ox = (Math.random() * 2 - 1) * shake;
      oy = (Math.random() * 2 - 1) * shake;
    }
    f.drawImage(this.canvas, ox, oy);
    if (hurt > 0) {
      f.fillStyle = `rgba(255,0,40,${0.35 * hurt / 0.35})`;
      f.fillRect(0, 0, W, H);
    }
    if (crt) {
      f.drawImage(this.scan, 0, 0);
      f.drawImage(this.vignette, 0, 0);
    }
    const v = this.viewCtx;
    const dpr = this.view.dpr || 1;
    v.setTransform(dpr, 0, 0, dpr, 0, 0);
    v.fillStyle = "#000";
    v.fillRect(0, 0, window.innerWidth, window.innerHeight);
    v.imageSmoothingEnabled = true;
    v.drawImage(this.frame, this.view.dx, this.view.dy, W * this.view.scale, H * this.view.scale);
  }

  drawArena(world, dt) {
    this.t += dt;
    this.ctx.drawImage(this.bg, 0, 0);
    for (const pk of this.packets) {
      pk[2] = (pk[2] + pk[3] * dt) % 1;
      let x, y;
      if (pk[0]) {
        y = ARENA_Y0 + (pk[1] % 16) * 40;
        x = ARENA_X0 + pk[2] * (ARENA_X1 - ARENA_X0);
      } else {
        x = ARENA_X0 + (pk[1] % 31) * 40;
        y = ARENA_Y0 + pk[2] * (ARENA_Y1 - ARENA_Y0);
      }
      this.glow(x, y, [70, 30, 140], 10);
      this.ctx.fillStyle = rgb([150, 90, 255]);
      this.ctx.fillRect(x - 2, y - 2, 4, 4);
    }
    const pulse = 0.5 + 0.5 * Math.sin(this.t * 2);
    const col = scaleC([80, 40, 160], 0.6 + 0.4 * pulse);
    this.poly(regularPoly(ARENA_CX, ARENA_CY, 70, 6, this.t * -0.2), null, rgb(col), 2);
    this.poly(regularPoly(ARENA_CX, ARENA_CY, 52, 6, this.t * 0.3), null, rgb(col), 2);
    this.glow(ARENA_CX, ARENA_CY, [40, 15, 80], 90);
    this.text("NOYAU", this.font("tiny", 15), [110, 80, 190], ARENA_CX, ARENA_CY);
  }

  drawWorld(world, dt, mouse, showCursor) {
    this.drawArena(world, dt);
    const t = world.time;
    const ctx = this.ctx;
    for (const s of world.pending) {
      const k = 1 - s.t / s.max;
      const col = ENEMY_TYPES[s.kind].color;
      if (s.kind === "boss") {
        for (let i = 0; i < 3; i++) {
          const rr = 30 + ((k * 3 + i / 3) % 1) * 120;
          ctx.strokeStyle = rgb(scaleC(C_BOSS, 1 - rr / 150));
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.arc(s.x, s.y, rr, 0, Math.PI * 2); ctx.stroke();
        }
        this.text("⚠", this.font("sym", 54), C_BOSS, s.x, s.y, "center", 1);
      } else {
        const rr = 26 - 14 * k;
        const c = Math.floor(t * 12) % 2 ? col : scaleC(col, 0.5);
        ctx.strokeStyle = rgb(c); ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(s.x, s.y, rr, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(s.x - rr - 6, s.y); ctx.lineTo(s.x - rr + 4, s.y);
        ctx.moveTo(s.x + rr - 4, s.y); ctx.lineTo(s.x + rr + 6, s.y);
        ctx.moveTo(s.x, s.y - rr - 6); ctx.lineTo(s.x, s.y - rr + 4);
        ctx.moveTo(s.x, s.y + rr - 4); ctx.lineTo(s.x, s.y + rr + 6);
        ctx.stroke();
      }
    }
    for (const it of world.pickups) {
      const blink = it.t < 3 && Math.floor(it.t * 8) % 2 === 0;
      if (blink) continue;
      if (it.kind === "bit") {
        this.glow(it.x, it.y, [20, 110, 60], 11);
        this.poly(regularPoly(it.x, it.y, 5, 4, t * 4 + it.x * 0.1), rgb(C_BIT));
      } else {
        const bob = Math.sin(t * 5) * 3;
        this.glow(it.x, it.y + bob, [30, 140, 70], 26);
        this.roundRect(it.x - 11, it.y + bob - 11, 22, 22, 5, rgb([10, 60, 30]), rgb(C_BIT), 2);
        ctx.fillStyle = rgb(WHITE);
        ctx.fillRect(it.x - 2, it.y + bob - 6, 4, 12);
        ctx.fillRect(it.x - 6, it.y + bob - 2, 12, 4);
      }
    }
    for (const r of world.rings) {
      const k = r.t / r.max;
      if (r.r > 1) {
        ctx.strokeStyle = rgb(scaleC(r.color, k));
        ctx.lineWidth = Math.max(1, r.w * k + 1);
        ctx.beginPath(); ctx.arc(r.x, r.y, r.r, 0, Math.PI * 2); ctx.stroke();
      }
    }
    const p = world.player;
    for (const e of world.enemies) this.drawEnemy(e, world, p);
    for (const b of world.ebullets) {
      this.glow(b.x, b.y, [150, 30, 100], b.r * 2.6);
      ctx.fillStyle = rgb(C_EBULLET);
      ctx.beginPath(); ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = rgb([255, 220, 240]);
      ctx.beginPath(); ctx.arc(b.x, b.y, Math.max(2, b.r * 0.5), 0, Math.PI * 2); ctx.fill();
    }
    for (const b of world.pbullets) {
      const col = b.crit ? YELLOW : [170, 250, 255];
      this.glow(b.x, b.y, b.crit ? [120, 100, 20] : [0, 90, 120], 12);
      ctx.strokeStyle = rgb(col);
      ctx.lineWidth = b.crit ? 4 : 3;
      ctx.beginPath();
      ctx.moveTo(b.x - b.vx * 0.02, b.y - b.vy * 0.02);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    }
    if (!world.dead) this.drawPlayer(world, p);
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    for (const q of world.particles) {
      const k = q[4] / q[5];
      ctx.fillStyle = rgb(scaleC(q[6], k));
      const sz = Math.max(1, q[7] * (0.5 + k));
      ctx.fillRect(q[0], q[1], sz, sz);
    }
    ctx.restore();
    for (const tx of world.texts) {
      const k = tx.t / tx.max;
      this.text(tx.text, this.font(tx.size ? "ui" : "small", tx.size ? 24 : 19), tx.color, tx.x, tx.y, "center", 0, Math.min(1, k * 2));
    }
    if (showCursor && mouse && !world.dead) {
      const [mx, my] = mouse;
      ctx.strokeStyle = rgb(CYAN); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(mx, my, 11, 0, Math.PI * 2); ctx.stroke();
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        ctx.beginPath();
        ctx.moveTo(mx + dx * 6, my + dy * 6);
        ctx.lineTo(mx + dx * 16, my + dy * 16);
        ctx.stroke();
      }
      ctx.fillStyle = rgb(WHITE);
      ctx.fillRect(mx - 1, my - 1, 3, 3);
    }
  }

  drawPlayer(world, p) {
    const blink = p.invuln > 0 && Math.floor(world.time * 20) % 2 === 0 && !p.dashing;
    const a = p.angle;
    const ctx = this.ctx;
    if (p.drones) {
      for (const [dx, dy] of world.drone_positions()) {
        this.glow(dx, dy, [120, 20, 100], 18);
        this.poly(regularPoly(dx, dy, 8, 4, world.time * 6), null, rgb(MAGENTA), 2);
        this.poly(regularPoly(dx, dy, 3, 4, world.time * 6), rgb(WHITE));
      }
    }
    if (blink) return;
    this.glow(p.x, p.y, [0, 90, 120], p.dashing ? 44 : 34);
    const nose = [p.x + Math.cos(a) * 20, p.y + Math.sin(a) * 20];
    const l = [p.x + Math.cos(a + 2.45) * 15, p.y + Math.sin(a + 2.45) * 15];
    const r = [p.x + Math.cos(a - 2.45) * 15, p.y + Math.sin(a - 2.45) * 15];
    const back = [p.x - Math.cos(a) * 6, p.y - Math.sin(a) * 6];
    this.poly([nose, l, back, r], rgb([0, 40, 60]), rgb(p.dashing ? WHITE : C_PLAYER), 3);
    ctx.fillStyle = rgb(WHITE);
    ctx.beginPath(); ctx.arc(p.x, p.y, 3, 0, Math.PI * 2); ctx.fill();
    const fl = 6 + 4 * Math.sin(world.time * 40);
    ctx.strokeStyle = rgb(MAGENTA); ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(back[0], back[1]);
    ctx.lineTo(p.x - Math.cos(a) * (10 + fl), p.y - Math.sin(a) * (10 + fl));
    ctx.stroke();
    if (p.shield > 0) {
      this.poly(regularPoly(p.x, p.y, 27, 6, world.time * 1.5), null, rgb([80, 160, 255]), 2);
      if (p.shield > 1) this.poly(regularPoly(p.x, p.y, 32, 6, -world.time), null, rgb([60, 110, 220]), 1);
    }
  }

  drawEnemy(e, world, p) {
    const col = e.flash > 0 ? WHITE : e.color;
    let k = 1;
    if (e.spawn_anim > 0) k = Math.max(0.2, 1 - e.spawn_anim / 0.35);
    const r = e.r * k;
    const x = e.x, y = e.y, t = world.time;
    this.glow(x, y, scaleC(e.color, 0.6), r * 2.6 + 8);
    const ctx = this.ctx;
    const kind = e.kind;
    if (kind === "ver") {
      const sp = Math.hypot(e.vx, e.vy) || 1;
      const ux = -e.vx / sp, uy = -e.vy / sp;
      for (const i of [3, 2, 1]) {
        ctx.strokeStyle = rgb(scaleC(col, 0.25 + 0.15 * (3 - i)));
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(x + ux * i * 8, y + uy * i * 8, Math.max(2, r * (0.75 - i * 0.12)), 0, Math.PI * 2);
        ctx.stroke();
      }
      const ang = Math.atan2(-uy, -ux);
      const pts = [
        [x + Math.cos(ang) * r * 1.2, y + Math.sin(ang) * r * 1.2],
        [x + Math.cos(ang + 2.4) * r, y + Math.sin(ang + 2.4) * r],
        [x + Math.cos(ang - 2.4) * r, y + Math.sin(ang - 2.4) * r],
      ];
      this.poly(pts, rgb(scaleC(col, 0.3)), rgb(col), 3);
    } else if (kind === "fork_mini") {
      this.poly(regularPoly(x, y, r, 6, e.angle * 2), null, rgb(col), 2);
    } else if (kind === "forkbomb") {
      this.poly(regularPoly(x, y, r, 6, e.angle), rgb(scaleC(col, 0.2)), rgb(col), 3);
      this.poly(regularPoly(x, y, r * 0.5, 6, -e.angle * 1.5), null, rgb(col), 2);
    } else if (kind === "trojan") {
      this.poly(regularPoly(x, y, r * 1.2, 4, e.angle * 0.5), rgb(scaleC(col, 0.2)), rgb(col), 3);
      this.poly(regularPoly(x, y, r * 0.6, 4, -e.angle * 0.5 + 0.78), null, rgb(col), 2);
      if (e.hp < e.maxhp) {
        ctx.fillStyle = rgb([60, 30, 10]);
        ctx.fillRect(x - 18, y - r - 14, 36, 4);
        ctx.fillStyle = rgb(col);
        ctx.fillRect(x - 18, y - r - 14, 36 * Math.max(0, e.hp / e.maxhp), 4);
      }
    } else if (kind === "spyware") {
      const pts = [[x, y - r * 1.3], [x + r, y], [x, y + r * 1.3], [x - r, y]];
      this.poly(pts, rgb(scaleC(col, 0.2)), rgb(col), 2);
      const ang = Math.atan2(p.y - y, p.x - x);
      ctx.strokeStyle = rgb(col); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(x, y, r * 0.45, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = rgb(WHITE);
      ctx.beginPath(); ctx.arc(x + Math.cos(ang) * r * 0.22, y + Math.sin(ang) * r * 0.22, Math.max(2, r * 0.2), 0, Math.PI * 2); ctx.fill();
    } else if (kind === "ransomware") {
      const spikes = [];
      for (let i = 0; i < 16; i++) {
        const rr = r * (i % 2 === 0 ? 1.25 : 0.75);
        const a = e.angle * 2 + i * Math.PI * 2 / 16;
        spikes.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]);
      }
      if (e.state === "aim") {
        const pulse = Math.floor(t * 20) % 2;
        this.dashed([x, y], [x + e.charge_dx * 360, y + e.charge_dy * 360], pulse ? [255, 60, 70] : [140, 30, 40]);
      }
      this.poly(spikes, rgb(scaleC(col, 0.25)), rgb(col), 2);
      this.text("$", this.font("small", 19), WHITE, x, y);
    } else if (kind === "boss") {
      this.drawBoss(e, world, p, col);
    }
  }

  dashed(a, b, col, dash = 14) {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const d = Math.hypot(dx, dy) || 1;
    const n = Math.floor(d / dash);
    const ctx = this.ctx;
    ctx.strokeStyle = rgb(col); ctx.lineWidth = 2;
    for (let i = 0; i < n; i += 2) {
      ctx.beginPath();
      ctx.moveTo(a[0] + dx * i / n, a[1] + dy * i / n);
      ctx.lineTo(a[0] + dx * (i + 1) / n, a[1] + dy * (i + 1) / n);
      ctx.stroke();
    }
  }

  drawBoss(e, world, p, col) {
    const x = e.x, y = e.y, r = e.r, t = world.time;
    if (e.state === "charge_aim") {
      this.dashed([x, y], [x + e.charge_dx * 600, y + e.charge_dy * 600], Math.floor(t * 16) % 2 ? [255, 60, 90] : [130, 20, 50], 18);
    }
    this.glow(x, y, [120, 10, 60], r * 3);
    this.poly(regularPoly(x, y, r, 8, e.angle), rgb(scaleC(col, 0.18)), rgb(col), 3);
    this.poly(regularPoly(x, y, r * 1.25, 8, -e.angle * 0.7), null, rgb(scaleC(col, 0.6)), 1);
    this.poly(regularPoly(x, y, r * 0.62, 4, -e.angle * 1.6), null, rgb(MAGENTA), 3);
    const pulse = 0.6 + 0.4 * Math.sin(t * (e.hp < e.maxhp * 0.5 ? 10 : 5));
    this.glow(x, y, scaleC([255, 80, 160], pulse), r * 0.8);
    const ang = Math.atan2(p.y - y, p.x - x);
    const ctx = this.ctx;
    ctx.fillStyle = rgb(WHITE);
    ctx.beginPath(); ctx.arc(x, y, r * 0.28, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = rgb([40, 0, 20]);
    ctx.beginPath(); ctx.arc(x + Math.cos(ang) * r * 0.12, y + Math.sin(ang) * r * 0.12, r * 0.14, 0, Math.PI * 2); ctx.fill();
  }

  hudSlots(maxHp, shieldMax) {
    let step = 29, heartW = 24, shieldStep = 24;
    let end = 24 + maxHp * step + shieldMax * shieldStep;
    if (end > 300) {
      step = 22; heartW = 18; shieldStep = 20;
      end = 24 + maxHp * step + shieldMax * shieldStep;
    }
    let dx0 = Math.max(250, end + 18);
    let px0 = dx0 + 150;
    if (px0 > 450) {
      px0 = 450;
      dx0 = Math.min(dx0, 300);
    }
    return { step, heartW, shieldStep, dx0, px0, dashW: 130, purgeW: 150 };
  }

  drawHud(world, layout, audio, autofire) {
    const p = world.player;
    const ctx = this.ctx;
    ctx.fillStyle = "rgba(6,3,18,0.92)";
    ctx.fillRect(0, 0, W, 76);
    ctx.strokeStyle = rgb([90, 30, 160]); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(0, 76); ctx.lineTo(W, 76); ctx.stroke();
    const slots = this.hudSlots(p.max_hp, p.shield_max);
    this.text("INTÉGRITÉ", this.font("tiny", 15), GREY, 24, 8, "topleft");
    let x = 24;
    for (let i = 0; i < p.max_hp; i++) {
      if (i < p.hp) {
        const c = p.hp > 2 ? C_BIT : RED;
        this.glow(x + slots.heartW / 2, 38, scaleC(c, 0.35), 16);
        this.roundRect(x, 30, slots.heartW, 16, 3, rgb(c));
      } else {
        this.roundRect(x, 30, slots.heartW, 16, 3, null, rgb([60, 40, 80]), 2);
      }
      x += slots.step;
    }
    for (let i = 0; i < p.shield_max; i++) {
      const c = i < p.shield ? [80, 160, 255] : [40, 50, 90];
      this.poly(regularPoly(x + 10, 38, 9, 6, 0.5), i < p.shield ? rgb(c) : null, rgb(c), 2);
      x += slots.shieldStep;
    }
    this.text("DASH", this.font("tiny", 15), GREY, slots.dx0, 8, "topleft");
    const k = 1 - (p.dash_cd_max ? p.dash_cd / p.dash_cd_max : 0);
    this.roundRect(slots.dx0, 32, slots.dashW, 12, 4, rgb([40, 30, 70]));
    this.roundRect(slots.dx0, 32, Math.max(0, slots.dashW * k), 12, 4, rgb(k >= 1 ? CYAN : [0, 140, 170]));
    const ready = world.purge_charge >= 1;
    let purgeLabel = "PURGE [E]";
    if (ready && slots.px0 + this.measure("PURGE [E]  PRÊTE !", this.font("tiny", 15)) < (W / 2 + 60) - 90) {
      purgeLabel = "PURGE [E]  PRÊTE !";
    }
    this.text(purgeLabel, this.font("tiny", 15), ready ? YELLOW : GREY, slots.px0, 8, "topleft");
    this.roundRect(slots.px0, 32, slots.purgeW, 12, 4, rgb([40, 30, 70]));
    const pc = ready && Math.floor(world.time * 6) % 2 ? YELLOW : ready ? [230, 160, 40] : MAGENTA;
    this.roundRect(slots.px0, 32, Math.max(0, slots.purgeW * world.purge_charge), 12, 4, rgb(pc));
    if (ready) this.glow(slots.px0 + slots.purgeW / 2, 38, [90, 70, 10], 40);
    const info = `${layout} · ${controls.moveLabel(layout)}  [Tab]     Musique ${audio.musicOn ? "ON" : "OFF"} [M]     Sons ${audio.sfxOn ? "ON" : "OFF"} [N]     Tir auto ${autofire ? "ON" : "OFF"} [F]`;
    this.text(info, this.font("tiny", 15), DIM, 24, 52, "topleft");
    this.text("VAGUE " + world.wave, this.font("hud", 28), WHITE, W / 2 + 60, 24, "center", 0.6);
    this.text("virus restants : " + world.remaining(), this.font("tiny", 15), GREY, W - 24, 52, "topright");
    if (world.combo >= 2) {
      const cx = 905;
      const mult = world.multiplier;
      const colc = mult > 1 ? YELLOW : WHITE;
      this.text("COMBO " + world.combo, this.font("tiny", 15), GREY, cx, 8, "midtop");
      this.text("×" + mult, this.font("hud", 28), colc, cx, 32, "center", mult > 1 ? 0.8 : 0);
      ctx.fillStyle = rgb(colc);
      ctx.fillRect(cx - 45, 54, 90 * Math.max(0, world.combo_timer) / 2.6, 4);
    }
    this.text("SCORE", this.font("tiny", 15), GREY, W - 24, 8, "topright");
    this.text(fmtInt(world.score), this.font("menu", 28), CYAN, W - 24, 24, "topright", 0.6);
    const b = world.boss;
    if (b && !b.dead) {
      const bw = 560;
      const x0 = W / 2 - bw / 2;
      this.text(`${b.name}  —  NIVEAU ${b.level}`, this.font("small", 19), C_BOSS, W / 2, 104, "center", 0.7);
      this.roundRect(x0, 118, bw, 10, 4, rgb([50, 10, 30]));
      this.roundRect(x0, 118, bw * Math.max(0, b.hp / b.maxhp), 10, 4, rgb(C_BOSS));
      this.roundRect(x0, 118, bw, 10, 4, null, rgb([255, 150, 200]), 1);
    }
    const bn = world.banner;
    if (bn) {
      const kk = bn.t / bn.max;
      const a = Math.min(1, (1 - kk) * 6, kk * 4);
      const y = 300;
      ctx.fillStyle = `rgba(5,2,15,${0.59 * Math.max(0, a)})`;
      ctx.fillRect(0, y - 60, W, 120);
      ctx.strokeStyle = rgb(scaleC(bn.color, a)); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(0, y - 60); ctx.lineTo(W, y - 60); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, y + 60); ctx.lineTo(W, y + 60); ctx.stroke();
      this.text(bn.title, this.font("title", 50), bn.color, W / 2, y - 14, "center", a > 0.8 ? 0.8 : 0, Math.max(0, a));
      if (bn.sub) this.text(bn.sub, this.font("ui", 24), WHITE, W / 2, y + 34, "center", 0, Math.max(0, a));
    }
  }

  drawTitleBg(dt) {
    this.t += dt;
    this.ctx.drawImage(this.titleBg, 0, 0);
    for (const [x, y, b] of this.stars) {
      const tw = 0.5 + 0.5 * Math.sin(this.t * 2 + b * 20);
      this.ctx.fillStyle = rgb(scaleC([200, 200, 255], 0.3 + 0.6 * tw * b));
      this.ctx.fillRect(x, y, 2, 2);
    }
    for (const col of this.rain) {
      col[1] += col[2] * dt;
      if (col[1] > 470) {
        col[1] = -300 + Math.random() * 260;
        col[0] = Math.floor(Math.random() * (W / 22)) * 22;
      }
      for (let i = 0; i < 8; i++) {
        const yy = col[1] - i * 22;
        if (yy > 0 && yy < 440) {
          const ch = "0123456789ABCDEF"[(Math.floor(this.t * 8) + i + col[0]) % 16];
          this.text(ch, this.font("term", 22), scaleC([90, 40, 160], 1 - i / 8), col[0], yy);
        }
      }
    }
    const hz = 455;
    const speed = (this.t * 0.6) % 1;
    const ctx = this.ctx;
    for (let i = 0; i < 14; i++) {
      const z = i + 1 - speed;
      const yy = hz + (H - hz) * ((z / 14) ** 2.2);
      ctx.strokeStyle = rgb(scaleC([255, 40, 200], 0.25 + 0.75 * z / 14));
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(W, yy); ctx.stroke();
    }
    for (let i = -12; i <= 12; i++) {
      ctx.strokeStyle = rgb([160, 30, 170]);
      ctx.lineWidth = i ? 1 : 2;
      ctx.beginPath();
      ctx.moveTo(640 + i * 22, hz);
      ctx.lineTo(640 + i * 150, H);
      ctx.stroke();
    }
    ctx.strokeStyle = rgb([255, 90, 230]); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(0, hz); ctx.lineTo(W, hz); ctx.stroke();
  }

  drawLogo(y, sub = true) {
    const t = this.t;
    const title = "NOYAU NÉON";
    const g = Math.floor(t * 7) % 23 === 0;
    const off = 4 + (g ? 6 : 0);
    this.text(title, this.font("title", 100), [255, 0, 90], W / 2 - off, y);
    this.text(title, this.font("title", 100), [0, 220, 255], W / 2 + off, y);
    this.text(title, this.font("title", 100), WHITE, W / 2, y, "center", 1);
    if (sub) {
      const line = "> root@noyau:~# ./defense --purge-all";
      const n = Math.min(line.length, Math.floor(t * 22));
      const cur = Math.floor(t * 3) % 2 ? "_" : " ";
      this.text(line.slice(0, n) + cur, this.font("term", 28), [120, 255, 160], W / 2, y + 78);
    }
  }

  drawMenuItems(items, sel, cx, y0, step = 46, font = null, width = 430) {
    font = font || this.font("menu", 30);
    const rects = [];
    items.forEach((label, i) => {
      const y = y0 + i * step;
      const r = { x: cx - width / 2, y: y - (step - 8) / 2, w: width, h: step - 8 };
      if (i === sel) {
        this.ctx.fillStyle = "rgba(0,240,255,0.16)";
        this.ctx.fillRect(r.x, r.y, r.w, r.h);
        this.roundRect(r.x, r.y, r.w, r.h, 6, null, rgb(CYAN), 2);
        this.text("▶", this.font("sym", 20), CYAN, r.x + 22, y);
        this.text("◀", this.font("sym", 20), CYAN, r.x + r.w - 22, y);
        this.text(label, font, WHITE, cx, y, "center", 0.6);
      } else {
        this.text(label, font, [170, 175, 215], cx, y);
      }
      rects.push(r);
    });
    return rects;
  }

  drawTitle(dt, items, sel, best, layout, audioNote = "") {
    this.drawTitleBg(dt);
    this.drawLogo(120);
    const panel = { x: W / 2 - 250, y: 238, w: 500, h: 330 };
    this.panel(panel.x, panel.y, panel.w, panel.h, MAGENTA, 0.8);
    const rects = this.drawMenuItems(items, sel, W / 2, panel.y + 42, 48);
    if (best) {
      this.text(`Meilleur score : ${fmtInt(best.score)}  —  ${best.nom} (vague ${best.vague})`, this.font("ui", 24), YELLOW, W / 2, 610, "center", 0.5);
    } else {
      this.text("Aucun score enregistré : à toi d'ouvrir le bal !", this.font("ui", 24), YELLOW, W / 2, 610);
    }
    const hint = `${layout === "AZERTY" ? "Z S" : "W S"} / ↑↓ : naviguer     Entrée : valider     Tab : AZERTY / QWERTY     Échap : quitter`;
    this.text(hint, this.font("small", 19), [200, 200, 230], W / 2, 652);
    this.text("v1.0  ·  Web", this.font("tiny", 15), DIM, W - 150, H - 14, "bottomright");
    this.text("Linux natif ↓", this.font("tiny", 15), [120, 200, 180], 16, H - 14, "bottomleft");
    if (audioNote) this.text(audioNote, this.font("tiny", 15), DIM, 16, H - 32, "bottomleft");
    return { rects, download: { x: 8, y: H - 28, w: 130, h: 24 } };
  }

  drawDownload(dt) {
    this.drawTitleBg(dt);
    this.ctx.fillStyle = "rgba(4,2,12,0.62)";
    this.ctx.fillRect(0, 0, W, H);
    this.text("VERSION LINUX NATIVE", this.font("title", 50), CYAN, W / 2, 90, "center", 0.7);
    this.panel(190, 150, 900, 430, MAGENTA, 0.86);
    this.text("Télécharge l'archive complète, testée, de Noyau Néon pour Linux.", this.font("ui", 24), WHITE, W / 2, 200);
    this.text("Python 3.8+  ·  pygame-ce  ·  numpy  ·  interface en français", this.font("small", 19), GREY, W / 2, 236);
    const btn = { x: W / 2 - 210, y: 270, w: 420, h: 56 };
    this.roundRect(btn.x, btn.y, btn.w, btn.h, 8, "rgba(0,240,255,0.16)", rgb(CYAN), 2);
    this.text("Télécharger noyau-neon-linux.tar.gz", this.font("menu", 26), WHITE, W / 2, btn.y + 28, "center", 0.5);
    this.text("Puis, dans un terminal :", this.font("small", 19), YELLOW, W / 2, 360);
    this.panel(250, 385, 780, 70, CYAN, 0.7);
    this.text("tar -xzf noyau-neon-linux.tar.gz && cd noyau-neon && ./play.sh", this.font("sym", 18), [120, 255, 160], W / 2, 420);
    this.text("play.sh crée au besoin un environnement local .venv et lance le jeu.", this.font("small", 19), GREY, W / 2, 480);
    this.text("Échap / Entrée : retour au menu", this.font("tiny", 15), GREY, W / 2, 540);
    return { downloadBtn: btn };
  }

  keycap(label, x, y, color = CYAN) {
    const font = this.font("small", 19);
    const tw = this.measure(label, font);
    const rect = { x, y: y - 14, w: tw + 18, h: 28 };
    this.roundRect(rect.x, rect.y, rect.w, rect.h, 6, rgb([16, 14, 40]), rgb(color), 2);
    this.text(label, font, WHITE, rect.x + rect.w / 2, y);
    return rect;
  }

  drawControls(dt, layout) {
    this.drawTitleBg(dt);
    this.ctx.fillStyle = "rgba(4,2,12,0.59)";
    this.ctx.fillRect(0, 0, W, H);
    this.text("CONTRÔLES & BESTIAIRE", this.font("title", 50), CYAN, W / 2, 52, "center", 0.7);
    this.text(`Disposition actuelle : ${layout}  (Tab pour changer)`, this.font("ui", 24), YELLOW, W / 2, 102);
    this.panel(40, 130, 640, 520, CYAN, 0.84);
    this.panel(700, 130, 540, 520, MAGENTA, 0.84);
    const [up, lf, dn, rt] = controls.moveLabels(layout);
    const cx = 150, cy = 200;
    for (const [lab, dx, dy] of [[up, 0, -1], [lf, -1, 0], [dn, 0, 0], [rt, 1, 0]]) {
      this.roundRect(cx + dx * 50 - 22, cy + 22 + dy * 46 - 20, 44, 40, 6, rgb([16, 14, 40]), rgb(YELLOW), 2);
      this.text(lab, this.font("ui", 24), WHITE, cx + dx * 50, cy + 22 + dy * 46);
    }
    this.text("ou", this.font("small", 19), GREY, cx + 105, cy + 22);
    const cx2 = cx + 210;
    for (const [lab, dx, dy] of [["↑", 0, -1], ["←", -1, 0], ["↓", 0, 0], ["→", 1, 0]]) {
      this.roundRect(cx2 + dx * 50 - 22, cy + 22 + dy * 46 - 20, 44, 40, 6, rgb([16, 14, 40]), rgb(CYAN), 2);
      this.text(lab, this.font("sym", 20), WHITE, cx2 + dx * 50, cy + 22 + dy * 46);
    }
    this.text("Déplacement", this.font("ui", 24), WHITE, cx2 + 110, cy + 20, "midleft");
    let y = 300;
    for (const [keys, action] of controls.helpLines(layout).slice(1)) {
      this.keycap(keys, 64, y);
      this.text(action, this.font("small", 19), WHITE, 400, y, "midleft");
      y += 38;
    }
    this.text("BESTIAIRE", this.font("hud", 30), MAGENTA, 970, 160, "center", 0.6);
    const bestiary = [
      ["ver", "Ver", "Rapide, fonce sur toi en ondulant."],
      ["forkbomb", "Fork bomb", "Se divise en deux à sa mort."],
      ["trojan", "Cheval de Troie", "Lent et costaud, libère 3 vers."],
      ["spyware", "Spyware", "Garde ses distances et tire."],
      ["ransomware", "Ransomware", "Vise puis charge en ligne droite."],
      ["boss", "Boss (vagues 5, 10…)", "Rootkit, Botnet… salves et charges."],
    ];
    y = 212;
    const sides = { ver: 3, forkbomb: 6, trojan: 4, spyware: 4, ransomware: 8, boss: 8 };
    for (const [kind, name, desc] of bestiary) {
      const col = ENEMY_TYPES[kind].color;
      const ix = 740;
      this.glow(ix, y + 8, scaleC(col, 0.4), 24);
      this.poly(regularPoly(ix, y + 8, 12, sides[kind], this.t), null, rgb(col), 2);
      this.text(name, this.font("ui", 24), col, ix + 32, y - 4, "midleft");
      this.text(desc, this.font("small", 19), [210, 210, 235], ix + 32, y + 22, "midleft");
      y += 66;
    }
    this.text("Tue vite pour enchaîner les combos (×8 max). Le dash rend invincible !", this.font("small", 19), YELLOW, W / 2, 674);
    this.text("Échap / Entrée : retour", this.font("tiny", 15), GREY, W / 2, 702);
  }

  drawScores(dt, board, highlight = null) {
    this.drawTitleBg(dt);
    this.ctx.fillStyle = "rgba(4,2,12,0.55)";
    this.ctx.fillRect(0, 0, W, H);
    this.text("MEILLEURS SCORES", this.font("title", 50), YELLOW, W / 2, 60, "center", 0.8);
    this.panel(190, 110, 900, 520, YELLOW, 0.86);
    this.drawScoreTable(board, { x: 190, y: 110, w: 900, h: 520 }, highlight);
    this.text("Sauvegarde : navigateur (localStorage)", this.font("tiny", 15), DIM, W / 2, 650);
    this.text("Échap / Entrée : retour", this.font("small", 19), GREY, W / 2, 684);
  }

  drawScoreTable(board, panel, highlight = null, compact = false) {
    const cols = compact
      ? [["#", 0.08], ["NOM", 0.18], ["SCORE", 0.72], ["VAGUE", 0.90]]
      : [["#", 0.06], ["NOM", 0.13], ["SCORE", 0.47], ["VAGUE", 0.62], ["VIRUS", 0.75], ["DATE", 0.88]];
    let y = panel.y + 34;
    for (const [name, fx] of cols) {
      this.text(name, this.font("tiny", 15), GREY, panel.x + panel.w * fx, y, name === "NOM" ? "midleft" : "center");
    }
    this.ctx.strokeStyle = rgb(scaleC(YELLOW, 0.4));
    this.ctx.beginPath();
    this.ctx.moveTo(panel.x + 20, y + 16);
    this.ctx.lineTo(panel.x + panel.w - 20, y + 16);
    this.ctx.stroke();
    y += 44;
    const step = compact ? 34 : 40;
    if (!board.entries.length) this.text("Aucun score pour l'instant.", this.font("ui", 24), GREY, panel.x + panel.w / 2, y + 60);
    board.entries.forEach((e, i) => {
      let col = WHITE;
      if (highlight != null && i + 1 === highlight) {
        this.roundRect(panel.x + 14, y - step / 2 + 2, panel.w - 28, step - 4, 6, rgb([60, 50, 10]), rgb(YELLOW), 1);
        col = YELLOW;
      } else if (i === 0) col = [255, 240, 170];
      const vals = { "#": String(i + 1), NOM: e.nom, SCORE: fmtInt(e.score), VAGUE: String(e.vague), VIRUS: String(e.kills), DATE: (e.date || "").slice(0, 10) };
      for (const [name, fx] of cols) {
        this.text(vals[name], this.font(name === "NOM" || name === "SCORE" ? "ui" : "small", name === "NOM" || name === "SCORE" ? 24 : 19),
          col, panel.x + panel.w * fx, y, name === "NOM" ? "midleft" : "center");
      }
      y += step;
    });
  }

  drawPause(items, sel) {
    this.ctx.fillStyle = "rgba(4,2,14,0.69)";
    this.ctx.fillRect(0, 0, W, H);
    const panel = { x: W / 2 - 270, y: H / 2 - 250, w: 540, h: 520 };
    this.panel(panel.x, panel.y, panel.w, panel.h, CYAN, 0.9);
    this.text("PAUSE", this.font("title", 50), CYAN, W / 2, panel.y + 48, "center", 0.8);
    this.text("Processus suspendu — SIGSTOP", this.font("term", 22), [120, 255, 160], W / 2, panel.y + 92);
    const rects = this.drawMenuItems(items, sel, W / 2, panel.y + 145, 46, this.font("ui", 24), 450);
    this.text("Échap / P : reprendre", this.font("tiny", 15), GREY, W / 2, panel.y + panel.h - 20);
    return rects;
  }

  drawUpgrades(world, choices, sel, anim) {
    this.ctx.fillStyle = "rgba(4,2,14,0.76)";
    this.ctx.fillRect(0, 0, W, H);
    this.text("VAGUE " + world.wave + " NETTOYÉE", this.font("title", 50), C_BIT, W / 2, 120, "center", 0.8);
    this.text("Choisis un patch de sécurité pour la suite", this.font("ui", 24), WHITE, W / 2, 172);
    const rects = [];
    const cw = 350, ch = 310;
    choices.forEach((key, i) => {
      const u = UPGRADES[key];
      const lvl = world.player.levels[key] || 0;
      const cx = W / 2 + (i - (choices.length - 1) / 2) * 390;
      const k = Math.min(1, Math.max(0, anim * 3 - i * 0.25));
      const yoff = (1 - k) * 60;
      const selected = i === sel;
      const r = { x: cx - cw / 2, y: 380 + yoff - (selected ? 12 : 0) - ch / 2, w: cw, h: ch };
      const col = selected ? YELLOW : [120, 90, 200];
      if (selected) this.glow(r.x + r.w / 2, r.y + r.h / 2, [40, 32, 8], 160);
      this.panel(r.x, r.y, r.w, r.h, col, 0.92, selected ? 3 : 2, [14, 8, 34]);
      this.roundRect(r.x + 14, r.y + 14, 36, 36, 6, null, rgb(col), 2);
      this.text(String(i + 1), this.font("ui", 24), WHITE, r.x + 32, r.y + 32);
      this.text(`Niv. ${lvl} → ${lvl + 1}`, this.font("tiny", 15), GREY, r.x + r.w - 16, r.y + 32, "midright");
      this.text(u.icone, this.font("sym", 54), selected ? YELLOW : CYAN, r.x + r.w / 2, r.y + 100, "center", 0.8);
      this.text(u.nom, this.font("menu", 24), [255, 255, 255], r.x + r.w / 2, r.y + 172, "center", 0);
      let yy = r.y + 214;
      for (const line of this.wrap(u.desc, this.font("small", 19), cw - 40)) {
        this.text(line, this.font("small", 19), [205, 210, 235], r.x + r.w / 2, yy);
        yy += 26;
      }
      const mx = u.max;
      const px = r.x + r.w / 2 - (mx - 1) * 10;
      for (let j = 0; j < mx; j++) {
        const c = j < lvl ? YELLOW : j === lvl ? C_BIT : [60, 50, 90];
        this.ctx.beginPath();
        this.ctx.arc(px + j * 20, r.y + r.h - 22, 5, 0, Math.PI * 2);
        if (j <= lvl) { this.ctx.fillStyle = rgb(c); this.ctx.fill(); }
        else { this.ctx.strokeStyle = rgb(c); this.ctx.stroke(); }
      }
      rects.push(r);
    });
    this.text("1 / 2 / 3   ou   ← → + Entrée   ou   clic", this.font("small", 19), GREY, W / 2, 590);
    const p = world.player;
    this.text(`Intégrité ${p.hp}/${p.max_hp}   ·   Cadence ${p.fire_rate.toFixed(1)}/s   ·   Dégâts ×${p.damage.toFixed(2)}   ·   Projectiles ${p.multishot}   ·   Score ${fmtInt(world.score)}`,
      this.font("small", 19), [150, 160, 200], W / 2, 628);
    return rects;
  }

  drawGameover(world, board, entering, name, rank, t) {
    this.ctx.fillStyle = "rgba(14,0,8,0.80)";
    this.ctx.fillRect(0, 0, W, H);
    const off = Math.floor(t * 10) % 7 === 0 ? 3 : 0;
    this.text("SYSTÈME COMPROMIS", this.font("title", 50), [0, 200, 255], W / 2 + off + 3, 70);
    this.text("SYSTÈME COMPROMIS", this.font("title", 50), RED, W / 2 - off, 70, "center", 0.9);
    this.text("kernel panic — not syncing: virus overload", this.font("term", 28), [255, 140, 150], W / 2, 118);
    this.panel(60, 160, 500, 460, RED, 0.88);
    this.panel(600, 160, 620, 460, YELLOW, 0.88);
    this.text("RAPPORT D'INCIDENT", this.font("hud", 30), RED, 310, 192, "center", 0.5);
    const stats = [
      ["Score", fmtInt(world.score)],
      ["Vague atteinte", String(world.wave)],
      ["Virus éliminés", String(world.kills)],
      ["Combo max", `${world.max_combo}  (×${Math.min(8, 1 + Math.floor(world.max_combo / 8))})`],
      ["Précision", `${Math.round(world.accuracy * 100)} %`],
      ["Boss vaincus", String(world.bosses_killed)],
      ["Purges lancées", String(world.purges)],
      ["Temps de survie", fmtTime(world.time)],
    ];
    let y = 244;
    for (const [k, v] of stats) {
      this.text(k, this.font("ui", 24), [200, 200, 225], 90, y, "midleft");
      this.text(v, this.font("ui", 24), k === "Score" ? CYAN : WHITE, 530, y, "midright", k === "Score" ? 0.5 : 0);
      y += 46;
    }
    if (entering) {
      this.text("NOUVEAU RECORD !", this.font("hud", 30), YELLOW, 910, 200, "center", 0.9);
      this.text("Tu entres dans le top 10. Entre ton nom :", this.font("ui", 24), WHITE, 910, 256);
      this.roundRect(710, 300, 400, 60, 8, rgb([20, 14, 40]), rgb(YELLOW), 2);
      const cur = Math.floor(t * 3) % 2 ? "_" : " ";
      this.text(name + cur, this.font("hud", 30), WHITE, 910, 330, "center", 0.5);
      this.text("12 caractères max · Retour arrière pour effacer", this.font("small", 19), GREY, 910, 390);
      this.text("Entrée : enregistrer", this.font("ui", 24), C_BIT, 910, 440);
    } else {
      this.text("MEILLEURS SCORES", this.font("hud", 30), YELLOW, 910, 192, "center", 0.5);
      this.drawScoreTable(board, { x: 600, y: 190, w: 620, h: 430 }, rank, true);
      this.text("Entrée : rejouer      Échap : menu principal", this.font("ui", 24), WHITE, W / 2, 662, "center", 0.4);
    }
    if (board.error) this.text("Attention : " + board.error, this.font("tiny", 15), RED, W / 2, 698);
  }

  drawCursor(mouse) {
    if (!mouse) return;
    const [mx, my] = mouse;
    this.poly([[mx, my], [mx + 14, my + 6], [mx + 6, my + 14]], rgb(CYAN));
  }

  hit(rect, x, y) {
    return x >= rect.x && x <= rect.x + rect.w && y >= rect.y && y <= rect.y + rect.h;
  }
}
