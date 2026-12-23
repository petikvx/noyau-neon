/** Audio procédural Web Audio : effets + musique synthwave. Débloqué à la 1re interaction. */

const RATE = 44100;

function midi(m) {
  return 440 * 2 ** ((m - 69) / 12);
}

function oscSample(kind, phase) {
  const p = phase - Math.floor(phase);
  if (kind === "sine") return Math.sin(Math.PI * 2 * phase);
  if (kind === "square") return Math.sin(Math.PI * 2 * phase) >= 0 ? 0.8 : -0.8;
  if (kind === "pulse") return p < 0.25 ? 0.8 : -0.8;
  if (kind === "saw") return 2 * p - 1;
  if (kind === "tri") return 2 * Math.abs(2 * p - 1) - 1;
  if (kind === "noise") return Math.random() * 2 - 1;
  return 0;
}

function renderOsc(kind, freqFn, dur) {
  const n = Math.max(1, Math.floor(RATE * dur));
  const out = new Float32Array(n);
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const f = typeof freqFn === "function" ? freqFn(i / n, i / RATE) : freqFn;
    out[i] = oscSample(kind, phase);
    phase += f / RATE;
  }
  return out;
}

function sweep(f0, f1, curve = 1) {
  return (t) => f0 * (f1 / f0) ** (t ** curve);
}

function decayArr(sig, rate) {
  const out = new Float32Array(sig.length);
  for (let i = 0; i < sig.length; i++) out[i] = sig[i] * Math.exp(-(i / RATE) * rate);
  return out;
}

function envArr(sig, a = 0.005, d = 0.1, s = 0, r = 0.05) {
  const n = sig.length;
  const out = new Float32Array(n);
  const ia = Math.min(Math.floor(a * RATE), n);
  const idd = Math.min(Math.floor(d * RATE), n - ia);
  const ir = Math.min(Math.floor(r * RATE), n);
  for (let i = 0; i < n; i++) {
    let e = s;
    if (i < ia) e = ia ? i / ia : 1;
    else if (i < ia + idd) e = 1 + (s - 1) * ((i - ia) / Math.max(1, idd));
    if (ir && i >= n - ir) e *= (n - i) / ir;
    out[i] = sig[i] * e;
  }
  return out;
}

function lowpass(sig, k = 8) {
  if (k <= 1) return sig;
  const out = new Float32Array(sig.length);
  let acc = 0;
  const buf = new Float32Array(k);
  let idx = 0;
  for (let i = 0; i < sig.length; i++) {
    acc -= buf[idx];
    buf[idx] = sig[i];
    acc += sig[i];
    idx = (idx + 1) % k;
    out[i] = acc / k;
  }
  return out;
}

function highpass(sig) {
  const out = new Float32Array(sig.length);
  let prev = 0;
  for (let i = 0; i < sig.length; i++) {
    out[i] = sig[i] - prev;
    prev = sig[i];
  }
  return out;
}

function mix(...parts) {
  const n = Math.max(...parts.map((p) => p.length));
  const out = new Float32Array(n);
  for (const p of parts) {
    for (let i = 0; i < p.length; i++) out[i] += p[i];
  }
  return out;
}

function scale(sig, g) {
  const out = new Float32Array(sig.length);
  for (let i = 0; i < sig.length; i++) out[i] = sig[i] * g;
  return out;
}

function concat(...parts) {
  const n = parts.reduce((s, p) => s + p.length, 0);
  const out = new Float32Array(n);
  let o = 0;
  for (const p of parts) {
    out.set(p, o);
    o += p.length;
  }
  return out;
}

function mul(a, b) {
  const n = Math.min(a.length, b.length);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = a[i] * b[i];
  return out;
}

function clipPeak(sig, peak = 1) {
  let m = 0;
  for (let i = 0; i < sig.length; i++) m = Math.max(m, Math.abs(sig[i]));
  if (m <= peak || m === 0) return sig;
  return scale(sig, peak / m);
}

function makeSfx() {
  const S = {};
  let d = 0.075;
  S.shoot = scale(decayArr(renderOsc("pulse", sweep(1500, 420), d), 40), 0.22);
  d = 0.06;
  S.hit = scale(decayArr(mix(scale(renderOsc("square", sweep(420, 180), d), 0.5), scale(lowpass(renderOsc("noise", 0, d), 3), 0.5)), 50), 0.25);
  d = 0.5;
  S.explode = scale(decayArr(mix(scale(lowpass(renderOsc("noise", 0, d), 10), 0.9), scale(renderOsc("sine", sweep(160, 40), d), 0.6)), 9), 0.45);
  d = 1.3;
  S.explode_big = scale(decayArr(mix(
    scale(lowpass(renderOsc("noise", 0, d), 18), 1),
    scale(renderOsc("sine", sweep(110, 28), d), 0.8),
    scale(renderOsc("square", sweep(220, 40), d), 0.15),
  ), 3.2), 0.6);
  S.boss_down = S.explode_big;
  d = 0.2;
  {
    const noise = renderOsc("noise", 0, d);
    const win = new Float32Array(noise.length);
    for (let i = 0; i < noise.length; i++) win[i] = Math.sin(Math.PI * i / noise.length);
    S.dash = scale(mix(scale(lowpass(mul(noise, win), 4), 0.5), scale(renderOsc("sine", sweep(300, 900), d), 0.2)), 0.4);
  }
  d = 0.05;
  S.pickup = scale(envArr(concat(renderOsc("square", 1320, d), renderOsc("square", 1980, d)), 0.002, 0.08), 0.13);
  S.heal = scale(concat(...[523.25, 659.25, 783.99, 1046.5].map((f) => decayArr(renderOsc("tri", f, 0.07), 12))), 0.35);
  S.upgrade = scale(concat(...[261.63, 329.63, 392, 523.25, 659.25, 783.99].map((f) => decayArr(renderOsc("square", f, 0.06), 10))), 0.22);
  S.wave_clear = scale(concat(...[392, 523.25, 659.25, 1046.5].map((f) => decayArr(renderOsc("pulse", f, 0.09), 8))), 0.25);
  S.wave_start = scale(concat(...[440, 660].map((f) => decayArr(renderOsc("pulse", f, 0.08), 10))), 0.18);
  S.combo = scale(concat(...[988, 1319, 1760].map((f) => renderOsc("square", f, 0.045))), 0.12);
  d = 1.6;
  S.boss_alert = (() => {
    const sig = renderOsc("square", (_t, sec) => ((sec * 3) % 1 < 0.5 ? 620 : 880), d);
    const out = new Float32Array(sig.length);
    for (let i = 0; i < sig.length; i++) {
      const tt = i / RATE;
      out[i] = sig[i] * 0.22 * Math.min(1, (d - tt) * 4);
    }
    return out;
  })();
  S.boss_spawn = scale(decayArr(mix(scale(renderOsc("saw", sweep(60, 30), 1), 0.6), scale(lowpass(renderOsc("noise", 0, 1), 20), 0.5)), 3), 0.5);
  S.boss_shoot = scale(decayArr(renderOsc("square", sweep(300, 120), 0.15), 18), 0.2);
  S.summon = scale(decayArr(renderOsc("tri", sweep(200, 800), 0.3), 6), 0.3);
  S.charge = (() => {
    const sig = renderOsc("saw", sweep(150, 600), 0.4);
    const out = new Float32Array(sig.length);
    for (let i = 0; i < sig.length; i++) out[i] = sig[i] * (0.1 + 0.9 * i / sig.length) * 0.16;
    return out;
  })();
  d = 0.35;
  S.hurt = scale(decayArr(mix(scale(renderOsc("saw", sweep(300, 70), d), 0.6), scale(lowpass(renderOsc("noise", 0, d), 4), 0.4)), 9), 0.45);
  S.shield = scale(decayArr(renderOsc("sine", sweep(1800, 900), 0.25), 12), 0.35);
  S.shield_up = scale(decayArr(renderOsc("sine", sweep(600, 1400), 0.15), 10), 0.2);
  d = 1;
  S.purge = scale(decayArr(mix(
    scale(renderOsc("sine", sweep(90, 30), d), 0.9),
    scale(lowpass(renderOsc("noise", 0, d), 6), 0.5),
    scale(renderOsc("saw", sweep(2000, 100, 0.5), d), 0.15),
  ), 3.5), 0.6);
  S.enemy_shoot = scale(decayArr(renderOsc("square", sweep(700, 300), 0.08), 25), 0.09);
  S.gameover = scale(concat(
    ...[523.25, 466.16, 415.3, 392, 311.13, 261.63].map((f) => envArr(renderOsc("square", f, 0.16), 0.005, 0.1, 0.5, 0.05)),
    decayArr(renderOsc("square", 130.8, 0.6), 3),
  ), 0.25);
  S.menu_move = scale(decayArr(renderOsc("square", 880, 0.035), 60), 0.12);
  S.menu_ok = scale(decayArr(concat(renderOsc("square", 660, 0.04), renderOsc("square", 1320, 0.07)), 18), 0.18);
  S.pause = scale(decayArr(renderOsc("tri", sweep(800, 400), 0.12), 10), 0.25);
  for (const k of Object.keys(S)) S[k] = clipPeak(S[k], 1);
  return S;
}

function makeMusic(bpm = 112, bars = 8) {
  const beat = 60 / bpm;
  const total = Math.floor(RATE * beat * 4 * bars);
  const out = new Float32Array(total);
  const step = beat / 4;
  const chords = [[57, [57, 60, 64]], [53, [53, 57, 60]], [48, [48, 52, 55]], [55, [55, 59, 62]]];

  function put(sig, t0, gain = 1) {
    const i0 = Math.floor(t0 * RATE);
    if (i0 >= total) return;
    const j = Math.min(total, i0 + sig.length);
    for (let i = i0; i < j; i++) out[i] += sig[i - i0] * gain;
  }

  for (let bar = 0; bar < bars; bar++) {
    const [root, notes] = chords[Math.floor(bar / 2) % 4];
    const tBar = bar * beat * 4;
    for (let k = 0; k < 8; k++) {
      const f = midi(root - 12 + (k % 2 ? 12 : 0));
      const d = beat / 2 * 0.95;
      put(envArr(lowpass(renderOsc("saw", f, d), 6), 0.004, 0.12, 0.5, 0.03), tBar + k * beat / 2, 0.30);
    }
    const seq = [0, 1, 2, 1, 0, 2, 1, 2];
    for (let k = 0; k < 16; k++) {
      const m = notes[seq[k % 8]] + 12 + (((Math.floor(k / 8) + bar) % 2) ? 12 : 0);
      const d = step * 0.9;
      const sig = decayArr(renderOsc("pulse", midi(m), d), 14);
      put(sig, tBar + k * step, 0.085);
      put(sig, tBar + k * step + beat * 0.75, 0.03);
    }
    if (bar % 2 === 0) {
      const d = beat * 8;
      let pad = new Float32Array(Math.floor(RATE * d));
      for (const m of notes) {
        for (const det of [0.997, 1.003]) {
          const s = renderOsc("saw", midi(m) * det, d);
          for (let i = 0; i < pad.length; i++) pad[i] += s[i] || 0;
        }
      }
      pad = envArr(lowpass(lowpass(pad, 24), 24), 0.6, 0.5, 0.7, 1);
      put(pad, tBar, 0.035);
    }
    for (let b = 0; b < 4; b++) {
      const tb = tBar + b * beat;
      const kick = decayArr(renderOsc("sine", sweep(150, 42), 0.22), 16);
      if (b === 0 || b === 2) put(kick, tb, 0.55);
      if (b === 1 || b === 3) {
        const sn = mix(decayArr(lowpass(renderOsc("noise", 0, 0.2), 2), 20), scale(decayArr(renderOsc("tri", 190, 0.2), 30), 0.5));
        put(sn, tb, 0.22);
      }
      for (let h = 0; h < 2; h++) {
        put(decayArr(highpass(renderOsc("noise", 0, 0.05)), 70), tb + h * beat / 2, h ? 0.06 : 0.04);
      }
    }
    if (bar === bars - 1) {
      for (let k = 0; k < 4; k++) {
        put(decayArr(lowpass(renderOsc("noise", 0, 0.12), 2), 25), tBar + 3 * beat + k * step, 0.12 + 0.03 * k);
      }
    }
  }
  let peak = 0;
  for (let i = 0; i < out.length; i++) peak = Math.max(peak, Math.abs(out[i]));
  if (!peak) peak = 1;
  for (let i = 0; i < out.length; i++) out[i] = out[i] / peak * 0.55;
  return out;
}

function toBuffer(ctx, sig) {
  const buf = ctx.createBuffer(1, sig.length, RATE);
  buf.copyToChannel(sig, 0);
  return buf;
}

export class AudioSys {
  constructor({ musicOn = true, sfxOn = true } = {}) {
    this.ctx = null;
    this.ok = false;
    this.unlocked = false;
    this.musicOn = musicOn;
    this.sfxOn = sfxOn;
    this.reason = "";
    this.buffers = {};
    this.musicBuf = null;
    this.musicSrc = null;
    this.musicGain = null;
    this.sfxGain = null;
    this.last = {};
    this.throttle = { shoot: 0.055, hit: 0.04, pickup: 0.035, explode: 0.03, enemy_shoot: 0.09, boss_shoot: 0.1 };
    this._sfx = null;
    this._music = null;
    this.duckOn = false;
  }

  unlock() {
    if (this.unlocked && this.ctx && this.ctx.state === "running") return true;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) {
        this.reason = "Web Audio indisponible";
        return false;
      }
      if (!this.ctx) this.ctx = new AC();
      if (this.ctx.state === "suspended") this.ctx.resume();
      if (!this._sfx) this._sfx = makeSfx();
      if (!this._music) this._music = makeMusic();
      if (!this.sfxGain) {
        this.sfxGain = this.ctx.createGain();
        this.sfxGain.gain.value = 1;
        this.sfxGain.connect(this.ctx.destination);
        this.musicGain = this.ctx.createGain();
        this.musicGain.gain.value = this.duckOn ? 0.35 : 0.8;
        this.musicGain.connect(this.ctx.destination);
      }
      if (!Object.keys(this.buffers).length) {
        for (const [name, sig] of Object.entries(this._sfx)) this.buffers[name] = toBuffer(this.ctx, sig);
        this.musicBuf = toBuffer(this.ctx, this._music);
      }
      this.ok = true;
      this.unlocked = true;
      this.reason = "";
      if (this.musicOn) this.startMusic();
      return true;
    } catch (ex) {
      this.reason = "audio indisponible (" + (ex && ex.message ? String(ex.message).slice(0, 60) : "erreur") + ")";
      this.ok = false;
      return false;
    }
  }

  play(name, volume = 1) {
    if (!this.ok || !this.sfxOn || !this.ctx) return false;
    const buf = this.buffers[name];
    if (!buf) return false;
    const now = this.ctx.currentTime;
    const thr = this.throttle[name] || 0;
    if (thr && now - (this.last[name] || -1) < thr) return false;
    this.last[name] = now;
    try {
      const src = this.ctx.createBufferSource();
      src.buffer = buf;
      const g = this.ctx.createGain();
      g.gain.value = volume;
      src.connect(g);
      g.connect(this.sfxGain);
      src.start();
      return true;
    } catch {
      return false;
    }
  }

  startMusic() {
    if (!this.ok || !this.musicOn || !this.musicBuf || !this.ctx) return;
    if (this.musicSrc) return;
    try {
      const src = this.ctx.createBufferSource();
      src.buffer = this.musicBuf;
      src.loop = true;
      src.connect(this.musicGain);
      src.start();
      this.musicSrc = src;
      this.musicGain.gain.value = this.duckOn ? 0.35 : 0.8;
    } catch {
      /* ignore */
    }
  }

  stopMusic() {
    if (this.musicSrc) {
      try { this.musicSrc.stop(); } catch { /* ignore */ }
      this.musicSrc = null;
    }
  }

  setMusic(on) {
    this.musicOn = on;
    if (on) this.startMusic();
    else this.stopMusic();
    return this.musicOn;
  }

  toggleMusic() {
    return this.setMusic(!this.musicOn);
  }

  toggleSfx() {
    this.sfxOn = !this.sfxOn;
    return this.sfxOn;
  }

  duck(on) {
    this.duckOn = on;
    if (this.musicGain) this.musicGain.gain.value = on ? 0.35 : 0.8;
  }
}

export { makeSfx, makeMusic, RATE };
