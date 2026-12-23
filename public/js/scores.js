/** Meilleurs scores et réglages persistants (localStorage). */

const SCORES_KEY = "noyau-neon-scores";
const SETTINGS_KEY = "noyau-neon-settings";
export const MAX_ENTRIES = 10;

function safeParse(raw) {
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export class ScoreBoard {
  constructor(storage = globalThis.localStorage) {
    this.storage = storage;
    this.entries = [];
    this.error = null;
    this.path = "localStorage · noyau-neon-scores";
    this.load();
  }

  load() {
    this.entries = [];
    this.error = null;
    try {
      const raw = this.storage ? this.storage.getItem(SCORES_KEY) : null;
      if (!raw) return this.entries;
      const parsed = safeParse(raw);
      if (parsed == null) {
        this.error = "scores illisibles (JSON)";
        return this.entries;
      }
      const items = parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed.scores || [] : parsed;
      if (!Array.isArray(items)) {
        this.error = "scores illisibles (format)";
        return this.entries;
      }
      for (const it of items) {
        if (it && typeof it === "object" && typeof it.score === "number") {
          this.entries.push({
            nom: String(it.nom || "???").slice(0, 12),
            score: it.score | 0,
            vague: (it.vague || 0) | 0,
            kills: (it.kills || 0) | 0,
            temps: Number(it.temps || 0) || 0,
            date: String(it.date || "").slice(0, 16),
          });
        }
      }
      this.entries.sort((a, b) => b.score - a.score);
      this.entries = this.entries.slice(0, MAX_ENTRIES);
    } catch (ex) {
      this.error = "scores illisibles (" + (ex && ex.name ? ex.name : "Error") + ")";
      this.entries = [];
    }
    return this.entries;
  }

  best() {
    return this.entries.length ? this.entries[0].score : 0;
  }

  qualifies(score) {
    if (score <= 0) return false;
    return this.entries.length < MAX_ENTRIES || score > this.entries[this.entries.length - 1].score;
  }

  add(nom, score, vague = 0, kills = 0, temps = 0) {
    nom = String(nom || "").trim().slice(0, 12) || "ANONYME";
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`;
    const e = { nom, score: score | 0, vague: vague | 0, kills: kills | 0, temps: Math.round(Number(temps) * 10) / 10, date };
    this.entries.push(e);
    this.entries.sort((a, b) => b.score - a.score);
    this.entries = this.entries.slice(0, MAX_ENTRIES);
    const rank = this.entries.indexOf(e) + 1 || null;
    this.save();
    return rank;
  }

  save() {
    try {
      if (!this.storage) throw new Error("no storage");
      this.storage.setItem(SCORES_KEY, JSON.stringify({ version: 1, scores: this.entries }));
      this.error = null;
      return true;
    } catch (ex) {
      this.error = "sauvegarde impossible (" + (ex && ex.name ? ex.name : "Error") + ")";
      return false;
    }
  }
}

const DEFAULTS = {
  disposition: "AZERTY",
  musique: true,
  sons: true,
  crt: true,
  plein_ecran: false,
  dernier_nom: "JOUEUR",
  tir_auto: false,
};

export class Settings {
  constructor(storage = globalThis.localStorage) {
    this.storage = storage;
    this.values = { ...DEFAULTS };
    try {
      const raw = this.storage ? this.storage.getItem(SETTINGS_KEY) : null;
      const parsed = raw ? safeParse(raw) : null;
      if (parsed && typeof parsed === "object") {
        for (const k of Object.keys(DEFAULTS)) {
          if (k in parsed) this.values[k] = parsed[k];
        }
      }
    } catch {
      /* ignore */
    }
    if (this.values.disposition !== "AZERTY" && this.values.disposition !== "QWERTY") {
      this.values.disposition = "AZERTY";
    }
  }

  get(k) {
    return k in this.values ? this.values[k] : DEFAULTS[k];
  }

  set(k, v) {
    this.values[k] = v;
  }

  save() {
    try {
      if (!this.storage) return false;
      this.storage.setItem(SETTINGS_KEY, JSON.stringify(this.values));
      return true;
    } catch {
      return false;
    }
  }
}

export { DEFAULTS };
