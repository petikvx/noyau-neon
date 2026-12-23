/** Boucle principale, états, menus et entrées de Noyau Néon (web). */

import * as controls from "./controls.js";
import { AudioSys } from "./audio.js";
import { Renderer, W, H } from "./render.js";
import { ScoreBoard, Settings } from "./scores.js";
import { World, Input, UPGRADES } from "./world.js";

const MENU_START = 0, MENU_LAYOUT = 1, MENU_HELP = 2, MENU_SCORES = 3, MENU_MUSIC = 4, MENU_QUIT = 5;

class App {
  constructor() {
    this.canvas = document.getElementById("game");
    this.settings = new Settings();
    this.board = new ScoreBoard();
    this.r = new Renderer(this.canvas);
    this.audio = new AudioSys({
      musicOn: !!this.settings.get("musique"),
      sfxOn: !!this.settings.get("sons"),
    });
    this.layout = this.settings.get("disposition") || "AZERTY";
    this.crt = !!this.settings.get("crt");
    this.autofire = !!this.settings.get("tir_auto");
    this.state = "title";
    this.prevState = "title";
    this.menuSel = 0;
    this.pauseSel = 0;
    this.upSel = 0;
    this.upChoices = [];
    this.upAnim = 0;
    this.world = null;
    this.held = new Set();
    this.heldCodes = new Set();
    this.mouse = [W / 2, H / 2];
    this.mouseDown = false;
    this.mouseLastMove = 0;
    this.edgeDash = false;
    this.edgePurge = false;
    this.entering = false;
    this.name = "";
    this.rank = null;
    this.goT = 0;
    this.menuRects = [];
    this.downloadHit = null;
    this.downloadBtn = null;
    this.quitNote = 0;
    this.last = performance.now();
    this.fps = 60;
    this.frames = 0;
    this.fpsT = 0;
    window.__noyau = this;
  }

  async start() {
    await this.r.loadFonts();
    this.r.resizeView();
    this.bind();
    requestAnimationFrame((t) => this.loop(t));
  }

  persist() {
    this.settings.set("disposition", this.layout);
    this.settings.set("musique", this.audio.musicOn);
    this.settings.set("sons", this.audio.sfxOn);
    this.settings.set("crt", this.crt);
    this.settings.set("tir_auto", this.autofire);
    this.settings.save();
  }

  unlockAudio() {
    this.audio.unlock();
  }

  menuItems() {
    return [
      "LANCER LA PARTIE",
      "Disposition : " + this.layout,
      "Contrôles & bestiaire",
      "Meilleurs scores",
      "Musique : " + (this.audio.musicOn ? "activée" : "coupée"),
      "Quitter",
    ];
  }

  pauseItems() {
    return [
      "Reprendre",
      "Disposition : " + this.layout,
      "Musique : " + (this.audio.musicOn ? "activée" : "coupée"),
      "Effets sonores : " + (this.audio.sfxOn ? "activés" : "coupés"),
      "Effet CRT : " + (this.crt ? "activé" : "désactivé"),
      "Contrôles",
      "Abandonner la partie",
    ];
  }

  toggleLayout() {
    this.layout = controls.otherLayout(this.layout);
    this.persist();
    this.audio.play("menu_move");
  }
  toggleMusic() {
    this.audio.toggleMusic();
    this.persist();
  }
  toggleSfx() {
    this.audio.toggleSfx();
    this.persist();
    this.audio.play("menu_ok");
  }
  toggleCrt() {
    this.crt = !this.crt;
    this.persist();
  }

  async toggleFullscreen() {
    try {
      if (!document.fullscreenElement) await document.documentElement.requestFullscreen();
      else await document.exitFullscreen();
    } catch {
      /* ignore */
    }
  }

  startGame() {
    this.unlockAudio();
    const vague = Math.max(1, parseInt(new URLSearchParams(location.search).get("vague") || "1", 10) || 1);
    this.world = new World(null, vague);
    this.state = "playing";
    this.held.clear();
    this.heldCodes.clear();
    this.mouseDown = false;
    this.audio.play("menu_ok");
    this.audio.duck(false);
    this.audio.startMusic();
  }

  toTitle() {
    this.state = "title";
    this.world = null;
    this.menuSel = 0;
    this.audio.duck(false);
    this.entering = false;
  }

  setPause(on) {
    if (on && this.state === "playing") {
      this.state = "paused";
      this.pauseSel = 0;
      this.audio.play("pause");
      this.audio.duck(true);
    } else if (!on && this.state === "paused") {
      this.state = "playing";
      this.audio.duck(false);
      this.held.clear();
      this.heldCodes.clear();
    }
  }

  chooseUpgrade(idx) {
    if (idx >= 0 && idx < this.upChoices.length) {
      this.world.choose_upgrade(this.upChoices[idx]);
      this.state = "playing";
      this.audio.duck(false);
      this.held.clear();
      this.heldCodes.clear();
    }
  }

  finishEntry() {
    const nm = this.name.trim() || "ANONYME";
    this.rank = this.board.add(nm, this.world.score, this.world.wave, this.world.kills, this.world.time);
    this.settings.set("dernier_nom", nm);
    this.settings.save();
    this.entering = false;
    this.audio.play("upgrade");
  }

  enterGameover() {
    this.state = "gameover";
    this.goT = 0;
    this.rank = null;
    this.mouseDown = false;
    this.audio.duck(true);
    this.board.load();
    this.entering = this.board.qualifies(this.world.score);
    this.name = this.entering ? String(this.settings.get("dernier_nom") || "").slice(0, 12) : "";
  }

  activateMenu() {
    const s = this.menuSel;
    if (s === MENU_START) this.startGame();
    else if (s === MENU_LAYOUT) this.toggleLayout();
    else if (s === MENU_HELP) { this.prevState = "title"; this.state = "help"; this.audio.play("menu_ok"); }
    else if (s === MENU_SCORES) { this.board.load(); this.state = "scores"; this.audio.play("menu_ok"); }
    else if (s === MENU_MUSIC) this.toggleMusic();
    else if (s === MENU_QUIT) {
      this.quitNote = 3;
      this.audio.play("menu_ok");
    }
  }

  activatePause() {
    const s = this.pauseSel;
    if (s === 0) this.setPause(false);
    else if (s === 1) this.toggleLayout();
    else if (s === 2) this.toggleMusic();
    else if (s === 3) this.toggleSfx();
    else if (s === 4) this.toggleCrt();
    else if (s === 5) { this.prevState = "paused"; this.state = "help"; }
    else if (s === 6) {
      this.world.dead = true;
      this.world.game_over = true;
      this.enterGameover();
    }
  }

  triggerDownload() {
    const a = document.createElement("a");
    a.href = "noyau-neon-linux.tar.gz";
    a.download = "noyau-neon-linux.tar.gz";
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  bind() {
    window.addEventListener("resize", () => this.r.resizeView());
    window.addEventListener("blur", () => {
      this.held.clear();
      this.heldCodes.clear();
      this.mouseDown = false;
      if (this.state === "playing") this.setPause(true);
    });
    const unlock = () => this.unlockAudio();
    window.addEventListener("pointerdown", unlock, { once: false });
    window.addEventListener("keydown", unlock, { once: false });

    this.canvas.addEventListener("contextmenu", (e) => e.preventDefault());
    this.canvas.addEventListener("mousemove", (e) => {
      this.mouse = this.r.toLogical(e.clientX, e.clientY);
      this.mouseLastMove = performance.now();
      if (this.state === "title" || this.state === "paused" || this.state === "upgrade") {
        this.menuRects.forEach((r, i) => {
          if (this.r.hit(r, this.mouse[0], this.mouse[1])) {
            if (this.state === "title") this.menuSel = i;
            else if (this.state === "paused") this.pauseSel = i;
            else this.upSel = i;
          }
        });
      }
    });
    this.canvas.addEventListener("mousedown", (e) => {
      this.unlockAudio();
      this.mouse = this.r.toLogical(e.clientX, e.clientY);
      if (this.state === "playing") {
        if (e.button === 0) this.mouseDown = true;
        else if (e.button === 2) this.edgeDash = true;
        else if (e.button === 1) { e.preventDefault(); this.edgePurge = true; }
        return;
      }
      if (e.button !== 0) return;
      if (this.state === "title") {
        if (this.downloadHit && this.r.hit(this.downloadHit, this.mouse[0], this.mouse[1])) {
          this.state = "download";
          this.audio.play("menu_ok");
          return;
        }
        this.menuRects.forEach((r, i) => {
          if (this.r.hit(r, this.mouse[0], this.mouse[1])) {
            this.menuSel = i;
            this.activateMenu();
          }
        });
      } else if (this.state === "download") {
        if (this.downloadBtn && this.r.hit(this.downloadBtn, this.mouse[0], this.mouse[1])) this.triggerDownload();
      } else if (this.state === "paused") {
        this.menuRects.forEach((r, i) => {
          if (this.r.hit(r, this.mouse[0], this.mouse[1])) {
            this.pauseSel = i;
            this.activatePause();
          }
        });
      } else if (this.state === "upgrade") {
        this.menuRects.forEach((r, i) => {
          if (this.r.hit(r, this.mouse[0], this.mouse[1])) this.chooseUpgrade(i);
        });
      }
    });
    window.addEventListener("mouseup", (e) => {
      if (e.button === 0) this.mouseDown = false;
    });

    window.addEventListener("keydown", (e) => {
      if (["Tab", "Space", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "F11"].includes(e.code) || e.key === " ") {
        e.preventDefault();
      }
      this.held.add(e.key);
      this.heldCodes.add(e.code);

      if (this.state === "gameover" && this.entering) {
        if (e.code === "Backspace") this.name = this.name.slice(0, -1);
        else if (e.code === "Enter" || e.code === "NumpadEnter") this.finishEntry();
        else if (e.code === "Escape") { this.name = ""; this.finishEntry(); }
        else if (e.key && e.key.length === 1 && this.name.length < 12 && !e.ctrlKey && !e.metaKey) {
          this.name += e.key.toUpperCase();
        }
        return;
      }

      if (e.code === "F11") { this.toggleFullscreen(); return; }
      if (e.code === "KeyM") { this.toggleMusic(); return; }
      if (e.code === "KeyN") { this.toggleSfx(); return; }
      if (e.code === "KeyC") { this.toggleCrt(); return; }
      if (e.code === "Tab") { this.toggleLayout(); return; }

      if (this.state === "title") this.keyTitle(e);
      else if (this.state === "help" || this.state === "scores" || this.state === "download") this.keyBack(e);
      else if (this.state === "playing") this.keyPlaying(e);
      else if (this.state === "paused") this.keyPaused(e);
      else if (this.state === "upgrade") this.keyUpgrade(e);
      else if (this.state === "gameover") this.keyGameover(e);
    });
    window.addEventListener("keyup", (e) => {
      this.held.delete(e.key);
      this.heldCodes.delete(e.code);
    });

    const fsBtn = document.getElementById("fs-btn");
    if (fsBtn) fsBtn.addEventListener("click", () => { this.unlockAudio(); this.toggleFullscreen(); });
  }

  keyTitle(e) {
    const n = this.menuItems().length;
    if (controls.isUp(e)) { this.menuSel = (this.menuSel - 1 + n) % n; this.audio.play("menu_move"); }
    else if (controls.isDown(e)) { this.menuSel = (this.menuSel + 1) % n; this.audio.play("menu_move"); }
    else if ((controls.isLeft(e) || controls.isRight(e)) && (this.menuSel === MENU_LAYOUT || this.menuSel === MENU_MUSIC)) this.activateMenu();
    else if (controls.CONFIRM_CODES.has(e.code)) this.activateMenu();
    else if (e.code === "Escape") this.quitNote = 3;
  }

  keyBack(e) {
    if (this.state === "download" && (e.code === "Enter" || e.code === "NumpadEnter")) {
      this.triggerDownload();
      return;
    }
    if (["Escape", "Enter", "NumpadEnter", "Space", "Backspace"].includes(e.code)) {
      if (this.state === "download" || this.state === "scores") this.state = "title";
      else this.state = this.prevState;
      this.audio.play("menu_move");
    }
  }

  keyPlaying(e) {
    if (controls.PAUSE_CODES.has(e.code)) this.setPause(true);
    else if (controls.DASH_CODES.has(e.code)) this.edgeDash = true;
    else if (controls.PURGE_CODES.has(e.code)) this.edgePurge = true;
    else if (e.code === "KeyF") {
      this.autofire = !this.autofire;
      this.persist();
      this.audio.play("menu_ok");
    }
  }

  keyPaused(e) {
    const n = this.pauseItems().length;
    if (controls.PAUSE_CODES.has(e.code)) this.setPause(false);
    else if (controls.isUp(e)) { this.pauseSel = (this.pauseSel - 1 + n) % n; this.audio.play("menu_move"); }
    else if (controls.isDown(e)) { this.pauseSel = (this.pauseSel + 1) % n; this.audio.play("menu_move"); }
    else if (controls.CONFIRM_CODES.has(e.code)) this.activatePause();
  }

  keyUpgrade(e) {
    const idx = controls.digitIndex(e.key, e.code);
    if (idx != null) { this.chooseUpgrade(idx); return; }
    if (controls.isLeft(e)) { this.upSel = (this.upSel - 1 + this.upChoices.length) % this.upChoices.length; this.audio.play("menu_move"); }
    else if (controls.isRight(e)) { this.upSel = (this.upSel + 1) % this.upChoices.length; this.audio.play("menu_move"); }
    else if (e.code === "Enter" || e.code === "NumpadEnter") this.chooseUpgrade(this.upSel);
  }

  keyGameover(e) {
    if (this.goT < 0.6) return;
    if (e.code === "Enter" || e.code === "NumpadEnter" || e.code === "Space") this.startGame();
    else if (e.code === "Escape") this.toTitle();
  }

  buildInput() {
    const w = this.world;
    const mv = controls.moveVector(this.held, this.heldCodes);
    let firing = this.mouseDown;
    let aim = this.mouse;
    if (this.autofire && w.enemies.length) {
      const p = w.player;
      const tgt = w.enemies.reduce((best, e) => ((e.x - p.x) ** 2 + (e.y - p.y) ** 2) < ((best.x - p.x) ** 2 + (best.y - p.y) ** 2) ? e : best);
      aim = [tgt.x, tgt.y];
      firing = true;
    }
    const inp = new Input(mv, aim, firing, this.edgeDash, this.edgePurge);
    this.edgeDash = false;
    this.edgePurge = false;
    return inp;
  }

  update(dt) {
    if (this.quitNote > 0) this.quitNote -= dt;
    if (this.state === "playing") {
      const w = this.world;
      w.update(dt, this.buildInput());
      for (const ev of w.pop_events()) this.audio.play(ev);
      if (w.upgrade_ready) {
        this.state = "upgrade";
        this.upChoices = w.roll_upgrades(3);
        this.upSel = 0;
        this.upAnim = 0;
        w.upgrade_ready = false;
        this.audio.duck(true);
        if (!this.upChoices.length) {
          w.start_wave(w.wave + 1);
          this.state = "playing";
        }
      } else if (w.game_over) this.enterGameover();
    } else if (this.state === "upgrade") this.upAnim += dt;
    else if (this.state === "gameover") {
      this.goT += dt;
      this.world.update(dt, new Input());
    }
  }

  draw(dt) {
    this.menuRects = [];
    this.downloadHit = null;
    this.downloadBtn = null;
    let shake = 0, hurt = 0;
    const audioNote = this.audio.unlocked ? "" : "Clique ou appuie sur une touche pour activer le son.";
    if (this.state === "title") {
      const best = this.board.entries[0] || null;
      const drawn = this.r.drawTitle(dt, this.menuItems(), this.menuSel, best, this.layout, audioNote);
      this.menuRects = drawn.rects;
      this.downloadHit = drawn.download;
      if (this.quitNote > 0) this.r.text("Ferme cet onglet pour quitter.", this.r.font("small", 19), [255, 225, 80], W / 2, 688);
    } else if (this.state === "help") this.r.drawControls(dt, this.layout);
    else if (this.state === "scores") this.r.drawScores(dt, this.board);
    else if (this.state === "download") {
      const d = this.r.drawDownload(dt);
      this.downloadBtn = d.downloadBtn;
    } else {
      const w = this.world;
      const showCursor = this.state === "playing" && !this.autofire;
      this.r.drawWorld(w, (this.state === "playing" || this.state === "gameover") ? dt : 0, this.mouse, showCursor);
      if (this.state !== "gameover") this.r.drawHud(w, this.layout, this.audio, this.autofire);
      shake = w.shake;
      hurt = w.hurt_flash;
      if (this.state === "paused") {
        this.menuRects = this.r.drawPause(this.pauseItems(), this.pauseSel);
        shake = 0;
      } else if (this.state === "upgrade") {
        this.menuRects = this.r.drawUpgrades(w, this.upChoices, this.upSel, this.upAnim);
      } else if (this.state === "gameover") {
        this.r.drawGameover(w, this.board, this.entering, this.name, this.rank, this.goT);
      }
    }
    if (["title", "help", "scores", "paused", "upgrade", "gameover", "download"].includes(this.state)) {
      if (performance.now() - this.mouseLastMove < 3000) this.r.drawCursor(this.mouse);
    }
    this.r.present(shake, this.crt, hurt);
    this.canvas.style.cursor = this.state === "playing" && !this.autofire ? "none" : "default";
  }

  loop(now) {
    const raw = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    this.frames += 1;
    this.fpsT += raw;
    if (this.fpsT >= 0.5) {
      this.fps = this.frames / this.fpsT;
      this.frames = 0;
      this.fpsT = 0;
    }
    this.update(raw);
    this.draw(raw);
    requestAnimationFrame((t) => this.loop(t));
  }
}

const app = new App();
app.start().catch((err) => {
  console.error(err);
  const el = document.getElementById("boot-error");
  if (el) {
    el.hidden = false;
    el.textContent = "Impossible de démarrer Noyau Néon : " + err.message;
  }
});
