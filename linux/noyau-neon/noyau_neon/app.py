"""Application : fenêtre, boucle principale, machine à états, pilote auto
(démo / tests) et scénario de test de bout en bout (--autotest)."""
import argparse
import json
import math
import os
import sys
import time
import traceback

import pygame

from . import controls
from .audio import Audio
from .render import Renderer, W, H
from .scores import ScoreBoard, Settings
from .world import World, Input, UPGRADES, ARENA_X0, ARENA_X1, ARENA_Y0, ARENA_Y1, ARENA_CX, ARENA_CY

VERSION = "1.0.0"
TITLE = "Noyau Néon — défense du noyau"


def audio_device_present():
    """True si un périphérique (ou un pilote factice explicite) est utilisable."""
    driver = os.environ.get("SDL_AUDIODRIVER", "").strip().lower()
    if driver in ("dummy", "disk"):
        return True
    if os.path.isdir("/dev/snd"):
        try:
            if any(name.startswith(("pcm", "control", "seq")) for name in os.listdir("/dev/snd")):
                return True
        except OSError:
            pass
    pulse = os.environ.get("PULSE_SERVER") or os.path.join("/run/user", str(os.getuid()), "pulse", "native")
    if pulse and os.path.exists(pulse):
        return True
    pipewire = os.environ.get("PIPEWIRE_RUNTIME_DIR") or os.path.join("/run/user", str(os.getuid()), "pipewire-0")
    if pipewire and os.path.exists(pipewire):
        return True
    return False

MENU_START, MENU_LAYOUT, MENU_HELP, MENU_SCORES, MENU_MUSIC, MENU_QUIT = range(6)


class Autopilot:
    """IA simple qui joue en envoyant de VRAIS événements clavier/souris à pygame."""

    def __init__(self, app):
        self.app = app
        self.held = set()
        self.mode = "survie"
        self.keyset = "AZERTY"
        self.t = 0.0

    def keys_for(self):
        if self.keyset == "AZERTY":
            return dict(up=(pygame.K_z, pygame.KSCAN_W), down=(pygame.K_s, pygame.KSCAN_S),
                        left=(pygame.K_q, pygame.KSCAN_A), right=(pygame.K_d, pygame.KSCAN_D))
        if self.keyset == "QWERTY":
            return dict(up=(pygame.K_w, pygame.KSCAN_W), down=(pygame.K_s, pygame.KSCAN_S),
                        left=(pygame.K_a, pygame.KSCAN_A), right=(pygame.K_d, pygame.KSCAN_D))
        return dict(up=(pygame.K_UP, pygame.KSCAN_UP), down=(pygame.K_DOWN, pygame.KSCAN_DOWN),
                    left=(pygame.K_LEFT, pygame.KSCAN_LEFT), right=(pygame.K_RIGHT, pygame.KSCAN_RIGHT))

    def release_all(self):
        for key, sc in list(self.held):
            post_key(pygame.KEYUP, key, sc)
        self.held.clear()

    def set_keyset(self, ks):
        if ks != self.keyset:
            self.release_all()
            self.keyset = ks

    def step(self, dt):
        self.t += dt
        w = self.app.world
        if w is None or w.dead:
            self.release_all()
            return
        p = w.player
        # direction souhaitée
        fx = fy = 0.0
        threats = [(e.x, e.y, e.r + 60) for e in w.enemies] + [(b["x"], b["y"], 50) for b in w.ebullets]
        if self.mode == "survie":
            for (x, y, rad) in threats:
                dx, dy = p.x - x, p.y - y
                d = math.hypot(dx, dy) or 1
                if d < 260:
                    f = (260 - d) / 260
                    fx += dx / d * f * (2.0 if rad > 55 else 1.4)
                    fy += dy / d * f * (2.0 if rad > 55 else 1.4)
            fx += (ARENA_CX - p.x) / 400.0
            fy += (ARENA_CY - p.y) / 300.0
            # tourne autour du centre pour rester mobile
            fx += -math.sin(self.t * 0.6) * 0.5
            fy += math.cos(self.t * 0.6) * 0.5
        else:  # mode "sacrifice" : fonce dans les virus pour terminer la partie
            tgt = min(w.enemies, key=lambda e: (e.x - p.x) ** 2 + (e.y - p.y) ** 2, default=None)
            if tgt:
                fx, fy = tgt.x - p.x, tgt.y - p.y
        want = set()
        k = self.keys_for()
        if fx > 0.3:
            want.add(k["right"])
        if fx < -0.3:
            want.add(k["left"])
        if fy > 0.3:
            want.add(k["down"])
        if fy < -0.3:
            want.add(k["up"])
        for item in self.held - want:
            post_key(pygame.KEYUP, *item)
        for item in want - self.held:
            post_key(pygame.KEYDOWN, *item)
        self.held = want
        # visée souris + tir
        tgt = min(w.enemies, key=lambda e: (e.x - p.x) ** 2 + (e.y - p.y) ** 2, default=None)
        if tgt:
            ax, ay = tgt.x + tgt.vx * 0.15, tgt.y + tgt.vy * 0.15
        else:
            ax, ay = ARENA_CX, ARENA_CY
        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=(int(ax), int(ay)), rel=(0, 0), buttons=(1, 0, 0)))
        if not self.app.mouse_down:
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(int(ax), int(ay)), button=1))
        if self.mode == "survie":
            close = any((b["x"] - p.x) ** 2 + (b["y"] - p.y) ** 2 < 60 ** 2 for b in w.ebullets) or \
                any((e.x - p.x) ** 2 + (e.y - p.y) ** 2 < (e.r + 40) ** 2 for e in w.enemies)
            if close and p.dash_cd <= 0:
                post_key(pygame.KEYDOWN, pygame.K_SPACE, pygame.KSCAN_SPACE)
                post_key(pygame.KEYUP, pygame.K_SPACE, pygame.KSCAN_SPACE)
            if w.purge_charge >= 1 and len(w.enemies) > 6:
                post_key(pygame.KEYDOWN, pygame.K_e, pygame.KSCAN_E)
                post_key(pygame.KEYUP, pygame.K_e, pygame.KSCAN_E)


def post_key(type_, key, scancode, mod=0, unicode=""):
    pygame.event.post(pygame.event.Event(type_, key=key, scancode=scancode, mod=mod, unicode=unicode))


class App:
    def __init__(self, args):
        self.args = args
        self.settings = Settings()
        self._want_audio = (not args.muet) and audio_device_present()
        if self._want_audio:
            pygame.mixer.pre_init(44100, -16, 2, 1024)
        elif "SDL_AUDIODRIVER" not in os.environ:
            # pygame.init() ouvre le mixer : on évite le bruit ALSA s'il n'y a pas de carte.
            os.environ["SDL_AUDIODRIVER"] = "dummy"
        pygame.init()
        pygame.display.set_caption(TITLE)
        flags = pygame.SCALED | pygame.RESIZABLE
        if args.plein_ecran or (self.settings["plein_ecran"] and not args.fenetre):
            flags |= pygame.FULLSCREEN
        try:
            self.screen = pygame.display.set_mode((W, H), flags, vsync=0 if args.autotest else 1)
        except Exception:
            self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        self._resizing = False
        pygame.mouse.set_visible(False)
        try:
            pygame.key.set_repeat(0)
        except Exception:
            pass
        self.r = Renderer()
        self.audio = Audio(enabled=self._want_audio, music_on=bool(self.settings["musique"]), sfx_on=bool(self.settings["sons"]))
        if not args.muet and not self._want_audio:
            self.audio.reason = "pas de périphérique audio : jeu sans son"
        self.board = ScoreBoard()
        layout = self.settings["disposition"]
        self.layout = layout if layout in controls.LAYOUTS else controls.guess_layout()
        self.crt = bool(self.settings["crt"])
        self.autofire = bool(self.settings["tir_auto"])
        self.state = "title"
        self.prev_state = "title"
        self.menu_sel = 0
        self.pause_sel = 0
        self.up_sel = 0
        self.up_choices = []
        self.up_anim = 0.0
        self.world = None
        self.held = set()
        self.held_sc = set()
        self.mouse = (W / 2, H / 2)
        self.mouse_down = False
        self.mouse_last_move = 0.0
        self.edge_dash = False
        self.edge_purge = False
        self.entering = False
        self.name = ""
        self.rank = None
        self.go_t = 0.0
        self.running = True
        self.clock = pygame.time.Clock()
        self.frame = 0
        self.exit_code = 0
        self.autopilot = Autopilot(self) if (args.demo or args.autotest) else None
        self.script = AutoTest(self, args.autotest) if args.autotest else None
        self.menu_rects = []
        self.fps_show = args.ips
        self.log("Noyau Néon %s — pygame %s — audio : %s%s" % (
            VERSION, pygame.version.ver, self.audio.status, (" (" + self.audio.reason + ")") if self.audio.reason else ""))
        self.audio.start_music()

    def log(self, msg):
        print("[noyau-neon] " + msg, flush=True)

    # ------------------------------------------------------------ actions
    def menu_items(self):
        return ["LANCER LA PARTIE", "Disposition : %s" % self.layout, "Contrôles & bestiaire", "Meilleurs scores",
                "Musique : %s" % ("activée" if self.audio.music_on else "coupée"), "Quitter"]

    def pause_items(self):
        return ["Reprendre", "Disposition : %s" % self.layout,
                "Musique : %s" % ("activée" if self.audio.music_on else "coupée"),
                "Effets sonores : %s" % ("activés" if self.audio.sfx_on else "coupés"),
                "Effet CRT : %s" % ("activé" if self.crt else "désactivé"),
                "Contrôles", "Abandonner la partie"]

    def toggle_layout(self):
        self.layout = controls.other_layout(self.layout)
        self.settings["disposition"] = self.layout
        self.settings.save()
        self.audio.play("menu_move")

    def toggle_music(self):
        on = self.audio.toggle_music()
        self.settings["musique"] = on
        self.settings.save()

    def toggle_sfx(self):
        on = self.audio.toggle_sfx()
        self.settings["sons"] = on
        self.settings.save()
        self.audio.play("menu_ok")

    def toggle_crt(self):
        self.crt = not self.crt
        self.settings["crt"] = self.crt
        self.settings.save()

    def resize_window(self, size):
        if self._resizing:
            return
        try:
            w, h = int(size[0]), int(size[1])
        except (TypeError, ValueError, IndexError):
            return
        if w < 320 or h < 180:
            return
        if self.screen is not None and self.screen.get_size() == (w, h):
            return
        self._resizing = True
        try:
            flags = pygame.RESIZABLE
            if self.screen is not None and (self.screen.get_flags() & pygame.FULLSCREEN):
                flags |= pygame.FULLSCREEN
            try:
                self.screen = pygame.display.set_mode((w, h), flags, vsync=0 if self.args.autotest else 1)
            except Exception:
                self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        finally:
            self._resizing = False

    def start_game(self):
        self.world = World(seed=self.args.graine, start_wave=max(1, self.args.vague))
        self.state = "playing"
        self.held.clear()
        self.held_sc.clear()
        self.mouse_down = False
        self.audio.play("menu_ok")
        self.audio.duck(False)
        self.audio.start_music()
        self.log("Nouvelle partie (vague %d)" % self.world.wave)

    def to_title(self):
        self.state = "title"
        self.world = None
        self.menu_sel = 0
        self.audio.duck(False)
        self.stop_text()

    def set_pause(self, on):
        if on and self.state == "playing":
            self.state = "paused"
            self.pause_sel = 0
            self.audio.play("pause")
            self.audio.duck(True)
        elif not on and self.state == "paused":
            self.state = "playing"
            self.audio.duck(False)
            self.held.clear()
            self.held_sc.clear()

    def choose_upgrade(self, idx):
        if 0 <= idx < len(self.up_choices):
            key = self.up_choices[idx]
            self.world.choose_upgrade(key)
            self.log("Amélioration choisie : %s" % UPGRADES[key]["nom"])
            self.state = "playing"
            self.audio.duck(False)
            self.held.clear()
            self.held_sc.clear()

    def start_text(self):
        try:
            pygame.key.start_text_input()
        except Exception:
            pass

    def stop_text(self):
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass

    def finish_entry(self):
        nm = self.name.strip() or "ANONYME"
        self.rank = self.board.add(nm, self.world.score, self.world.wave, self.world.kills, self.world.time)
        self.settings["dernier_nom"] = nm
        self.settings.save()
        self.entering = False
        self.stop_text()
        self.audio.play("upgrade")
        self.log("Score enregistré : %s — %d (rang %s)" % (nm, self.world.score, self.rank))

    # ------------------------------------------------------------ événements
    def handle_event(self, ev):
        if ev.type == pygame.QUIT:
            self.running = False
            return
        if ev.type == pygame.WINDOWFOCUSLOST:
            self.held.clear()
            self.held_sc.clear()
            self.mouse_down = False
            if self.state == "playing" and not self.autopilot:
                self.set_pause(True)
            return
        if ev.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED, getattr(pygame, "WINDOWRESIZED", -1)):
            size = getattr(ev, "size", None) or (getattr(ev, "w", None), getattr(ev, "h", None))
            if not size or size[0] is None:
                size = (getattr(ev, "x", 0), getattr(ev, "y", 0))
            self.resize_window(size)
            return
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = self.r.to_logical(ev.pos)
            self.mouse_last_move = time.monotonic()
            if self.state in ("title", "paused", "upgrade"):
                rects = self.menu_rects
                for i, r in enumerate(rects):
                    if r.collidepoint(self.mouse):
                        if self.state == "title" and self.menu_sel != i:
                            self.menu_sel = i
                        elif self.state == "paused":
                            self.pause_sel = i
                        elif self.state == "upgrade":
                            self.up_sel = i
            return
        if ev.type == pygame.MOUSEBUTTONDOWN:
            self.mouse = self.r.to_logical(ev.pos)
            if self.state == "playing":
                if ev.button == 1:
                    self.mouse_down = True
                elif ev.button == 3:
                    self.edge_dash = True
                elif ev.button == 2:
                    self.edge_purge = True
            elif ev.button == 1:
                for i, r in enumerate(self.menu_rects):
                    if r.collidepoint(self.mouse):
                        if self.state == "title":
                            self.menu_sel = i
                            self.activate_menu()
                        elif self.state == "paused":
                            self.pause_sel = i
                            self.activate_pause()
                        elif self.state == "upgrade":
                            self.choose_upgrade(i)
                        break
            return
        if ev.type == pygame.MOUSEBUTTONUP:
            if ev.button == 1:
                self.mouse_down = False
            return
        if ev.type == pygame.TEXTINPUT:
            if self.state == "gameover" and self.entering:
                for ch in ev.text:
                    if ch.isprintable() and len(self.name) < 12:
                        self.name += ch.upper()
            return
        if ev.type == pygame.KEYUP:
            self.held.discard(ev.key)
            self.held_sc.discard(getattr(ev, "scancode", None))
            return
        if ev.type != pygame.KEYDOWN:
            return
        key = ev.key
        sc = getattr(ev, "scancode", None)
        self.held.add(key)
        if sc is not None:
            self.held_sc.add(sc)
        # saisie du nom : aucune autre touche n'est interprétée
        if self.state == "gameover" and self.entering:
            if key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.finish_entry()
            elif key == pygame.K_ESCAPE:
                self.name = ""
                self.finish_entry()
            return
        # raccourcis globaux
        if key == pygame.K_F11:
            try:
                pygame.display.toggle_fullscreen()
                surf = pygame.display.get_surface()
                if surf is not None:
                    self.screen = surf
                self.settings["plein_ecran"] = not self.settings["plein_ecran"]
                self.settings.save()
            except Exception:
                pass
            return
        if key == pygame.K_m:
            self.toggle_music()
            return
        if key == pygame.K_n:
            self.toggle_sfx()
            return
        if key == pygame.K_c:
            self.toggle_crt()
            return
        if key == pygame.K_TAB:
            self.toggle_layout()
            return
        getattr(self, "key_" + self.state)(ev)

    def key_title(self, ev):
        n = len(self.menu_items())
        if controls.is_up(ev):
            self.menu_sel = (self.menu_sel - 1) % n
            self.audio.play("menu_move")
        elif controls.is_down(ev):
            self.menu_sel = (self.menu_sel + 1) % n
            self.audio.play("menu_move")
        elif (controls.is_left(ev) or controls.is_right(ev)) and self.menu_sel in (MENU_LAYOUT, MENU_MUSIC):
            self.activate_menu()
        elif ev.key in controls.CONFIRM_KEYS:
            self.activate_menu()
        elif ev.key == pygame.K_ESCAPE:
            self.running = False

    def activate_menu(self):
        s = self.menu_sel
        if s == MENU_START:
            self.start_game()
        elif s == MENU_LAYOUT:
            self.toggle_layout()
        elif s == MENU_HELP:
            self.prev_state = "title"
            self.state = "help"
            self.audio.play("menu_ok")
        elif s == MENU_SCORES:
            self.board.load()
            self.state = "scores"
            self.audio.play("menu_ok")
        elif s == MENU_MUSIC:
            self.toggle_music()
        elif s == MENU_QUIT:
            self.running = False

    def key_help(self, ev):
        if ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_BACKSPACE):
            self.state = self.prev_state
            self.audio.play("menu_move")

    def key_scores(self, ev):
        if ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_BACKSPACE):
            self.state = "title"
            self.audio.play("menu_move")

    def key_playing(self, ev):
        if ev.key in controls.PAUSE_KEYS:
            self.set_pause(True)
        elif ev.key in controls.DASH_KEYS:
            self.edge_dash = True
        elif ev.key in controls.PURGE_KEYS:
            self.edge_purge = True
        elif ev.key == pygame.K_f:
            self.autofire = not self.autofire
            self.settings["tir_auto"] = self.autofire
            self.settings.save()
            self.audio.play("menu_ok")

    def key_paused(self, ev):
        n = len(self.pause_items())
        if ev.key in controls.PAUSE_KEYS:
            self.set_pause(False)
        elif controls.is_up(ev):
            self.pause_sel = (self.pause_sel - 1) % n
            self.audio.play("menu_move")
        elif controls.is_down(ev):
            self.pause_sel = (self.pause_sel + 1) % n
            self.audio.play("menu_move")
        elif ev.key in controls.CONFIRM_KEYS:
            self.activate_pause()

    def activate_pause(self):
        s = self.pause_sel
        if s == 0:
            self.set_pause(False)
        elif s == 1:
            self.toggle_layout()
        elif s == 2:
            self.toggle_music()
        elif s == 3:
            self.toggle_sfx()
        elif s == 4:
            self.toggle_crt()
        elif s == 5:
            self.prev_state = "paused"
            self.state = "help"
        elif s == 6:
            self.world.dead = True
            self.world.game_over = True
            self.enter_gameover()

    def key_upgrade(self, ev):
        idx = controls.digit_index(ev.key, getattr(ev, "scancode", None))
        if idx is not None:
            self.choose_upgrade(idx)
            return
        if controls.is_left(ev):
            self.up_sel = (self.up_sel - 1) % len(self.up_choices)
            self.audio.play("menu_move")
        elif controls.is_right(ev):
            self.up_sel = (self.up_sel + 1) % len(self.up_choices)
            self.audio.play("menu_move")
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.choose_upgrade(self.up_sel)

    def key_gameover(self, ev):
        if self.go_t < 0.6:
            return
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.start_game()
        elif ev.key == pygame.K_ESCAPE:
            self.to_title()

    def enter_gameover(self):
        self.state = "gameover"
        self.go_t = 0.0
        self.rank = None
        self.mouse_down = False
        self.audio.duck(True)
        self.board.load()
        self.entering = self.board.qualifies(self.world.score)
        self.name = (self.settings["dernier_nom"] or "")[:12] if self.entering else ""
        if self.entering:
            self.start_text()
        self.log("Game over — score %d, vague %d, %d virus" % (self.world.score, self.world.wave, self.world.kills))

    # ------------------------------------------------------------ boucle
    def build_input(self):
        w = self.world
        mv = controls.move_vector(self.held, self.held_sc)
        firing = self.mouse_down
        aim = self.mouse
        if self.autofire and w.enemies:
            p = w.player
            tgt = min(w.enemies, key=lambda e: (e.x - p.x) ** 2 + (e.y - p.y) ** 2)
            aim = (tgt.x, tgt.y)
            firing = True
        inp = Input(mv, aim, firing, self.edge_dash, self.edge_purge)
        self.edge_dash = False
        self.edge_purge = False
        return inp

    def update(self, dt):
        if self.state == "playing":
            w = self.world
            w.update(dt, self.build_input())
            for ev in w.pop_events():
                self.audio.play(ev)
            if w.upgrade_ready:
                self.state = "upgrade"
                self.up_choices = w.roll_upgrades(3)
                self.up_sel = 0
                self.up_anim = 0.0
                w.upgrade_ready = False
                self.audio.duck(True)
                if not self.up_choices:  # tout est au maximum
                    w.start_wave(w.wave + 1)
                    self.state = "playing"
            elif w.game_over:
                self.enter_gameover()
        elif self.state == "upgrade":
            self.up_anim += dt
        elif self.state == "gameover":
            self.go_t += dt
            w = self.world
            w.update(dt, Input())

    def draw(self, dt):
        c = self.r.canvas
        self.menu_rects = []
        shake = 0.0
        hurt = 0.0
        fps = int(self.clock.get_fps()) if self.fps_show else None
        if self.state == "title":
            best = self.board.entries[0] if self.board.entries else None
            note = "" if self.audio.ok else "Son indisponible sur ce système : le jeu tourne en silence."
            self.menu_rects = self.r.draw_title(c, dt, self.menu_items(), self.menu_sel, best, self.layout, note)
        elif self.state == "help":
            self.r.draw_controls(c, dt, self.layout)
        elif self.state == "scores":
            self.r.draw_scores(c, dt, self.board)
        else:
            w = self.world
            show_cursor = self.state == "playing" and not self.autofire
            self.r.draw_world(c, w, dt if self.state in ("playing", "gameover") else 0.0, self.mouse, show_cursor)
            if self.state != "gameover":
                self.r.draw_hud(c, w, self.layout, self.audio, self.autofire, fps)
            shake = w.shake
            hurt = w.hurt_flash
            if self.state == "paused":
                self.menu_rects = self.r.draw_pause(c, self.pause_items(), self.pause_sel, self.layout)
                shake = 0
            elif self.state == "upgrade":
                self.menu_rects = self.r.draw_upgrades(c, w, self.up_choices, self.up_sel, self.up_anim)
            elif self.state == "gameover":
                self.r.draw_gameover(c, w, self.board, self.entering, self.name, self.rank, self.go_t)
        if self.state in ("title", "help", "scores", "paused", "upgrade") or (self.state == "gameover"):
            mx, my = self.mouse
            if time.monotonic() - self.mouse_last_move < 3 and not self.autopilot:
                pygame.draw.polygon(c, (0, 240, 255), [(mx, my), (mx + 14, my + 6), (mx + 6, my + 14)])
        self.r.present(self.screen, shake, self.crt, hurt)
        pygame.display.flip()

    def run(self):
        fixed = self.args.autotest is not None or self.args.dt_fixe
        try:
            while self.running:
                raw = self.clock.tick(0 if fixed else 60) / 1000.0
                dt = 1 / 60 if fixed else min(raw, 1 / 20)
                if self.script:
                    self.script.step(dt)
                if self.autopilot and self.state == "playing":
                    self.autopilot.step(dt)
                for ev in pygame.event.get():
                    self.handle_event(ev)
                if not self.running:
                    break
                self.update(dt)
                self.draw(dt)
                if self.script:
                    self.script.after_draw()
                self.frame += 1
                if self.args.images and self.frame >= self.args.images:
                    self.log("Arrêt après %d images (mode test)." % self.frame)
                    break
                if self.args.demo and self.state == "title" and self.frame > 60:
                    self.start_game()
                if self.args.demo and self.state == "upgrade" and self.up_anim > 0.8:
                    self.choose_upgrade(0)
                if self.args.demo and self.state == "gameover" and self.go_t > 3:
                    if self.entering:
                        self.finish_entry()
                    else:
                        self.start_game()
        except Exception:
            traceback.print_exc()
            self.exit_code = 1
        finally:
            self.settings.save()
            pygame.quit()
        if self.script:
            self.exit_code = self.exit_code or self.script.result()
        return self.exit_code


class AutoTest:
    """Scénario de bout en bout : vrais événements injectés + captures PNG."""

    def __init__(self, app, outdir):
        self.app = app
        self.out = outdir
        os.makedirs(outdir, exist_ok=True)
        self.t = 0.0
        self.phase = 0
        self.phase_t = 0.0
        self.shots = []
        self.checks = {}
        self.pending_shot = None
        self.errors = []

    def key(self, key, sc, unicode=""):
        post_key(pygame.KEYDOWN, key, sc, unicode=unicode)
        post_key(pygame.KEYUP, key, sc)

    def shot(self, name):
        self.pending_shot = name

    def after_draw(self):
        if self.pending_shot:
            path = os.path.join(self.out, self.pending_shot)
            pygame.image.save(self.app.screen, path)
            self.shots.append(path)
            self.app.log("Capture : %s" % path)
            self.pending_shot = None

    def next(self):
        self.phase += 1
        self.phase_t = 0.0

    def check(self, name, ok):
        self.checks[name] = bool(ok)
        if not ok:
            self.errors.append(name)
            self.app.log("ÉCHEC : " + name)

    def step(self, dt):
        a = self.app
        self.t += dt
        self.phase_t += dt
        pt = self.phase_t
        ph = self.phase
        if self.t > 400:
            self.errors.append("délai dépassé en phase %d" % ph)
            a.running = False
            return
        if 7 <= ph <= 14 and a.world is not None and not a.world.dead:
            a.world.player.hp = a.world.player.max_hp  # le pilote de test ne doit pas mourir trop tôt
        if ph == 0 and pt > 1.2:
            self.check("titre affiché", a.state == "title")
            self.shot("01-ecran-titre.png")
            self.next()
        elif ph == 1 and pt > 0.2:
            before = a.layout
            self.key(pygame.K_TAB, pygame.KSCAN_TAB)
            self.keep = before
            self.next()
        elif ph == 2 and pt > 0.1:
            self.check("bascule AZERTY/QWERTY", a.layout != self.keep)
            if a.layout != "AZERTY":
                self.key(pygame.K_TAB, pygame.KSCAN_TAB)
            # menu : descendre jusqu'à « Contrôles » avec S puis valider
            self.key(pygame.K_s, pygame.KSCAN_S)
            self.key(pygame.K_s, pygame.KSCAN_S)
            self.next()
        elif ph == 3 and pt > 0.1:
            self.check("navigation menu (S)", a.menu_sel == MENU_HELP)
            self.key(pygame.K_RETURN, pygame.KSCAN_RETURN)
            self.next()
        elif ph == 4 and pt > 0.6:
            self.check("écran contrôles", a.state == "help")
            self.shot("02-controles.png")
            self.next()
        elif ph == 5 and pt > 0.2:
            self.key(pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
            self.key(pygame.K_z, pygame.KSCAN_W)
            self.key(pygame.K_z, pygame.KSCAN_W)
            self.next()
        elif ph == 6 and pt > 0.1:
            self.check("retour menu + navigation (Z)", a.state == "title" and a.menu_sel == MENU_START)
            self.key(pygame.K_RETURN, pygame.KSCAN_RETURN)
            self.next()
        elif ph == 7:
            if pt < 0.05:
                self.check("partie lancée", a.state == "playing")
                self.x0 = a.world.player.x
                a.autopilot.set_keyset("AZERTY")
                a.autopilot.mode = "survie"
            if pt > 3.0:
                a.autopilot.set_keyset("QWERTY")
            if pt > 5.0:
                a.autopilot.set_keyset("FLECHES")
            busy = len(a.world.enemies) >= 10 and len(a.world.pbullets) >= 2 and len(a.world.particles) > 30
            if a.state == "playing" and ((pt > 6.0 and busy) or pt > 25):
                self.check("déplacement clavier", abs(a.world.player.x - self.x0) > 1 or a.world.player.y != 0)
                self.check("tirs émis", a.world.shots > 0)
                self.check("virus touchés", a.world.hits > 0)
                self.shot("03-action.png")
                self.next()
            elif a.state == "upgrade" and a.up_anim > 0.3:
                self.choose_first = True
                a.choose_upgrade(0)
            if pt > 60:
                self.check("action (timeout)", False)
                self.next()
        elif ph == 8 and pt > 0.3:
            a.autopilot.release_all()
            self.key(pygame.K_p, pygame.KSCAN_P)
            self.next()
        elif ph == 9 and pt > 0.4:
            self.check("pause", a.state == "paused")
            self.shot("04-pause.png")
            self.next()
        elif ph == 10 and pt > 0.2:
            self.key(pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
            self.next()
        elif ph == 11:
            if pt < 0.05:
                self.check("reprise", a.state == "playing")
            if a.state == "upgrade" and a.up_anim > 0.9:
                self.shot("05-ameliorations.png")
                self.next()
            if pt > 180:
                self.check("écran d'améliorations atteint", False)
                self.next()
        elif ph == 12 and pt > 0.2:
            w = a.world
            self.lv_before = dict(w.player.levels)
            self.wave_before = w.wave
            # touche « 2 » d'un clavier AZERTY sans Maj → keycode « é », scancode 2
            post_key(pygame.KEYDOWN, 0xE9, pygame.KSCAN_2, unicode="é")
            post_key(pygame.KEYUP, 0xE9, pygame.KSCAN_2)
            self.next()
        elif ph == 13 and pt > 0.2:
            w = a.world
            self.check("amélioration appliquée (touche 2 AZERTY)", a.state == "playing" and w.wave == self.wave_before + 1
                       and sum(w.player.levels.values()) == sum(self.lv_before.values()) + 1)
            # saute directement à une vague de boss pour le test
            w.enemies.clear()
            w.pending.clear()
            w.start_wave(10)
            self.next()
        elif ph == 14:
            w = a.world
            if w.boss is not None and pt > 6 and (w.ebullets or pt > 12):
                self.check("boss présent", True)
                self.shot("06-boss.png")
                self.next()
            if pt > 40:
                self.check("boss apparu", False)
                self.next()
        elif ph == 15:
            a.autopilot.mode = "sacrifice"
            w = a.world
            w.player.shield = 0
            w.player.shield_max = 0
            if a.state == "gameover" and a.go_t > 1.2:
                self.check("game over", True)
                self.check("saisie du nom proposée", a.entering)
                self.shot("07-game-over-saisie.png")
                self.next()
            if pt > 90:
                self.check("game over atteint", False)
                self.next()
        elif ph == 16 and pt > 0.2:
            a.name = ""
            for ch in "TEST":
                pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, text=ch))
            post_key(pygame.KEYDOWN, pygame.K_RETURN, pygame.KSCAN_RETURN)
            self.next()
        elif ph == 17 and pt > 1.0:
            self.check("score enregistré", any(e["nom"] == "TEST" for e in a.board.entries) and a.rank is not None)
            self.check("fichier de scores écrit", os.path.exists(a.board.path))
            self.shot("08-game-over-scores.png")
            self.next()
        elif ph == 18 and pt > 0.3:
            self.key(pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
            self.next()
        elif ph == 19 and pt > 0.3:
            self.check("retour au titre", a.state == "title")
            a.running = False
            self.next()

    def result(self):
        rep = dict(captures=self.shots, verifications=self.checks, erreurs=self.errors,
                   images=self.app.frame, duree_simulee=round(self.t, 1), audio=self.app.audio.status,
                   audio_raison=self.app.audio.reason)
        try:
            with open(os.path.join(self.out, "rapport-autotest.json"), "w", encoding="utf-8") as f:
                json.dump(rep, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        ok = not self.errors and self.phase >= 20
        self.app.log("AUTOTEST %s — %d vérifications, %d erreurs, %d images" % (
            "RÉUSSI" if ok else "ÉCHOUÉ", len(self.checks), len(self.errors), self.app.frame))
        return 0 if ok else 2


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="noyau-neon", description="Noyau Néon — shooter arcade roguelite cyber/rétro.")
    p.add_argument("--muet", action="store_true", help="désactive complètement l'audio")
    p.add_argument("--plein-ecran", action="store_true", help="démarre en plein écran")
    p.add_argument("--fenetre", action="store_true", help="force le mode fenêtré")
    p.add_argument("--demo", action="store_true", help="mode démo : l'IA joue toute seule")
    p.add_argument("--images", type=int, default=0, metavar="N", help="quitte après N images (test de fumée)")
    p.add_argument("--autotest", metavar="DOSSIER", default=None, help="scénario de test complet avec captures PNG")
    p.add_argument("--vague", type=int, default=1, help="vague de départ (entraînement)")
    p.add_argument("--graine", type=int, default=None, help="graine aléatoire")
    p.add_argument("--ips", action="store_true", help="affiche les images par seconde")
    p.add_argument("--dt-fixe", action="store_true", help="pas de temps fixe (tests)")
    p.add_argument("--version", action="version", version="Noyau Néon " + VERSION)
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.muet:
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    if args.autotest and args.vague == 1:
        args.vague = 6
    if args.autotest and args.graine is None:
        args.graine = 2027
    app = App(args)
    return app.run()
