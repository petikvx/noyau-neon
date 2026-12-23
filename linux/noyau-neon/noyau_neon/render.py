"""Rendu néon / CRT : arène, entités, HUD et écrans (titre, aide, pause,
améliorations, game over, scores)."""
import math
import os
import random

import pygame

from . import controls
from .world import (ARENA_X0, ARENA_Y0, ARENA_X1, ARENA_Y1, ARENA_CX, ARENA_CY, UPGRADES,
                    ENEMY_TYPES, C_PLAYER, C_EBULLET, C_BIT, C_BOSS, C_WORM, C_TROJAN, C_SPY,
                    C_FORK, C_RANSOM)

W, H = 1280, 720
FONT_DIR = os.path.join(os.path.dirname(__file__), "assets", "fonts")

CYAN = (0, 240, 255)
MAGENTA = (255, 60, 200)
YELLOW = (255, 225, 80)
WHITE = (240, 245, 255)
GREY = (140, 150, 180)
DIM = (90, 95, 130)
RED = (255, 70, 90)
GREEN = C_BIT
BG_TOP = (8, 4, 24)
BG_BOT = (20, 6, 38)


def scale(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))), max(0, min(255, int(c[2] * k))))


def lerp_c(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def fmt_int(n):
    return "{:,}".format(int(n)).replace(",", "\u202f")


def fmt_time(s):
    s = int(s)
    return "%d min %02d s" % (s // 60, s % 60)


def _font(name, size):
    path = os.path.join(FONT_DIR, name)
    try:
        return pygame.font.Font(path, size)
    except Exception:
        return pygame.font.Font(None, int(size * 1.3))


def regular_poly(cx, cy, r, n, rot=0.0):
    return [(cx + math.cos(rot + i * math.tau / n) * r, cy + math.sin(rot + i * math.tau / n) * r) for i in range(n)]


class Renderer:
    def __init__(self):
        self.canvas = pygame.Surface((W, H)).convert()
        self.frame = pygame.Surface((W, H)).convert()
        # scale, offset_x, offset_y du dernier present() — sert à mapper la souris
        self.view = (1.0, 0, 0)
        self.f_title = _font("Orbitron.ttf", 100)
        self.f_title.bold = True
        self.f_h1 = _font("Orbitron.ttf", 50)
        self.f_h1.bold = True
        self.f_h2 = _font("Orbitron.ttf", 30)
        self.f_hud = _font("Orbitron.ttf", 28)
        self.f_hud.bold = True
        self.f_menu = _font("ChakraPetch-Bold.ttf", 30)
        self.f_ui = _font("ChakraPetch-SemiBold.ttf", 24)
        self.f_small = _font("ChakraPetch-Medium.ttf", 19)
        self.f_tiny = _font("ChakraPetch-SemiBold.ttf", 15)
        self.f_term = _font("VT323-Regular.ttf", 28)
        self.f_term_s = _font("VT323-Regular.ttf", 22)
        self.f_sym = _font("DejaVuSans-Bold.ttf", 20)
        self.f_icon = _font("DejaVuSans-Bold.ttf", 54)
        self._glow = {}
        self._text = {}
        self.bg = self._make_arena_bg()
        self.title_bg = self._make_title_bg()
        self.scan = self._make_scanlines()
        self.vignette = self._make_vignette()
        self.packets = [[random.choice([0, 1]), random.randint(0, 30), random.uniform(0, 1), random.uniform(0.08, 0.22)]
                        for _ in range(16)]
        self.stars = [(random.randint(0, W), random.randint(0, 380), random.random()) for _ in range(90)]
        self.rain = [[random.randint(0, W // 22) * 22, random.uniform(-400, 400), random.uniform(40, 110)] for _ in range(26)]
        self.t = 0.0

    # ------------------------------------------------------------ ressources
    def glow(self, color, radius):
        radius = max(2, int(radius))
        key = (color, radius)
        s = self._glow.get(key)
        if s is None:
            s = pygame.Surface((radius * 2, radius * 2)).convert()
            s.fill((0, 0, 0))
            for i in range(radius, 0, -1):
                k = (1 - i / radius) ** 2.0 * 0.85
                pygame.draw.circle(s, scale(color, k), (radius, radius), i)
            if len(self._glow) > 500:
                self._glow.clear()
            self._glow[key] = s
        return s

    def blit_glow(self, surf, color, x, y, radius):
        g = self.glow(color, radius)
        surf.blit(g, (int(x - radius), int(y - radius)), special_flags=pygame.BLEND_ADD)

    def text_surfaces(self, text, font, color, glow):
        key = (text, id(font), color, glow)
        v = self._text.get(key)
        if v is None:
            crisp = font.render(text, True, color).convert_alpha()
            g = None
            pad = 0
            if glow:
                base = font.render(text, True, scale(color, glow * 0.8), (0, 0, 0)).convert()
                w, h = base.get_size()
                pad = max(10, h // 2)
                big = pygame.Surface((w + 2 * pad, h + 2 * pad)).convert()
                big.fill((0, 0, 0))
                big.blit(base, (pad, pad))
                sw, sh = max(2, (w + 2 * pad) // 4), max(2, (h + 2 * pad) // 4)
                small = pygame.transform.smoothscale(big, (sw, sh))
                small = pygame.transform.smoothscale(small, (max(1, sw // 2), max(1, sh // 2)))
                g = pygame.transform.smoothscale(small, (w + 2 * pad, h + 2 * pad))
            if len(self._text) > 700:
                self._text.clear()
            v = (crisp, g, pad)
            self._text[key] = v
        return v

    def text(self, surf, text, font, color, pos, anchor="center", glow=0.0, alpha=255):
        crisp, g, pad = self.text_surfaces(text, font, color, glow)
        r = crisp.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
        if g is not None and alpha > 0:
            surf.blit(g, (r.x - pad, r.y - pad), special_flags=pygame.BLEND_ADD)
            if glow > 0.9:
                surf.blit(g, (r.x - pad, r.y - pad), special_flags=pygame.BLEND_ADD)
        if alpha < 255:
            crisp = crisp.copy()
            crisp.set_alpha(alpha)
        surf.blit(crisp, r)
        return r

    def wrap(self, text, font, width):
        words = [w for w in text.split(" ") if w]
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if font.size(test)[0] <= width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def panel(self, surf, rect, border=CYAN, alpha=200, width=2, fill=(10, 6, 28)):
        rect = pygame.Rect(rect)
        p = pygame.Surface(rect.size, pygame.SRCALPHA)
        p.fill((*fill, alpha))
        surf.blit(p, rect)
        pygame.draw.rect(surf, scale(border, 0.35), rect.inflate(6, 6), 1, border_radius=10)
        pygame.draw.rect(surf, border, rect, width, border_radius=8)

    def keycap(self, surf, label, x, y, font=None, color=CYAN, anchor="midleft"):
        font = font or self.f_small
        tw, th = font.size(label)
        rect = pygame.Rect(0, 0, tw + 18, th + 6)
        setattr(rect, anchor, (int(x), int(y)))
        pygame.draw.rect(surf, (16, 14, 40), rect, border_radius=6)
        pygame.draw.rect(surf, color, rect, 2, border_radius=6)
        pygame.draw.line(surf, scale(color, 0.5), (rect.x + 4, rect.bottom + 1), (rect.right - 4, rect.bottom + 1), 2)
        self.text(surf, label, font, WHITE, rect.center)
        return rect

    def _make_arena_bg(self):
        s = pygame.Surface((W, H)).convert()
        for y in range(H):
            s.fill(lerp_c(BG_TOP, BG_BOT, y / H), (0, y, W, 1))
        grid = pygame.Surface((W, H)).convert()
        grid.fill((0, 0, 0))
        for x in range(ARENA_X0, ARENA_X1 + 1, 40):
            c = (40, 20, 80) if (x - ARENA_X0) % 160 else (60, 30, 120)
            pygame.draw.line(grid, c, (x, ARENA_Y0), (x, ARENA_Y1))
        for y in range(ARENA_Y0, ARENA_Y1 + 1, 40):
            c = (40, 20, 80) if (y - ARENA_Y0) % 160 else (60, 30, 120)
            pygame.draw.line(grid, c, (ARENA_X0, y), (ARENA_X1, y))
        s.blit(grid, (0, 0), special_flags=pygame.BLEND_ADD)
        # bordure néon
        r = pygame.Rect(ARENA_X0, ARENA_Y0, ARENA_X1 - ARENA_X0, ARENA_Y1 - ARENA_Y0)
        pygame.draw.rect(s, (40, 10, 70), r.inflate(14, 14), 4, border_radius=6)
        pygame.draw.rect(s, (90, 30, 160), r.inflate(6, 6), 2, border_radius=4)
        pygame.draw.rect(s, CYAN, r, 2)
        # coins
        for (cx, cy, dx, dy) in [(ARENA_X0, ARENA_Y0, 1, 1), (ARENA_X1, ARENA_Y0, -1, 1),
                                 (ARENA_X0, ARENA_Y1, 1, -1), (ARENA_X1, ARENA_Y1, -1, -1)]:
            pygame.draw.line(s, MAGENTA, (cx, cy), (cx + 40 * dx, cy), 4)
            pygame.draw.line(s, MAGENTA, (cx, cy), (cx, cy + 40 * dy), 4)
        # texte terminal décoratif
        f = _font("VT323-Regular.ttf", 20)
        deco = ["0x7FFE:KERNEL_SPACE", "IRQ 0x21 OK", "PID 1 /sbin/init", "sched: RT throttling",
                "fw: drop SRC=10.6.6.6", "mm: page fault @0xDEAD"]
        for i, line in enumerate(deco):
            img = f.render(line, True, (55, 40, 100))
            x = ARENA_X0 + 14 if i % 2 == 0 else ARENA_X1 - 14 - img.get_width()
            y = ARENA_Y0 + 12 + (i // 2) * 200 + (0 if i % 2 == 0 else 100)
            s.blit(img, (x, y))
        return s

    def _make_title_bg(self):
        s = pygame.Surface((W, H)).convert()
        hz = 455
        for y in range(H):
            if y < hz:
                c = lerp_c((6, 2, 22), (70, 10, 80), (y / hz) ** 1.6)
            else:
                c = lerp_c((30, 4, 50), (6, 2, 18), (y - hz) / (H - hz))
            s.fill(c, (0, y, W, 1))
        # soleil rétro
        sun = pygame.Surface((360, 360), pygame.SRCALPHA)
        for y in range(360):
            c = lerp_c((255, 230, 90), (255, 40, 150), y / 360)
            half = math.sqrt(max(0, 180 ** 2 - (y - 180) ** 2))
            if y > 170 and ((y - 170) // 9) % 3 == 0 and y < 350:
                continue  # bandes
            pygame.draw.line(sun, (*c, 255), (180 - half, y), (180 + half, y))
        glow = self.glow((120, 20, 90), 260)
        s.blit(glow, (640 - 260, hz - 170 - 260), special_flags=pygame.BLEND_ADD)
        sun_cut = sun.subsurface((0, 0, 360, 360 - 160 + 70)).copy()
        s.blit(sun_cut, (640 - 180, hz - 230))
        # montagnes
        pts = [(0, hz)]
        rnd = random.Random(3)
        x = 0
        while x < W:
            x += rnd.randint(40, 110)
            dist = abs(x - 640) / 640
            hgt = rnd.randint(10, 70) * (0.25 + dist)
            pts.append((x, hz - hgt))
        pts.append((W, hz))
        pygame.draw.polygon(s, (14, 4, 30), pts)
        pygame.draw.lines(s, (200, 40, 220), False, pts, 2)
        return s

    def _make_scanlines(self):
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        for y in range(0, H, 3):
            s.fill((0, 0, 0, 52), (0, y, W, 1))
        return s

    def _make_vignette(self):
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        try:
            import numpy as np
            yy, xx = np.mgrid[0:H, 0:W]
            d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
            a = np.clip((d - 0.75) * 260, 0, 170).astype(np.uint8)
            s.fill((0, 0, 0, 255))
            alpha = pygame.surfarray.pixels_alpha(s)
            alpha[:, :] = a.T
            del alpha
        except Exception:
            for i in range(30):
                pygame.draw.rect(s, (0, 0, 0, 5), (i, i, W - 2 * i, H - 2 * i), 1)
        return s

    # ------------------------------------------------------------ présentation
    def present(self, screen, shake=0.0, crt=True, hurt=0.0):
        ox = oy = 0
        if shake > 0.5:
            ox = int(random.uniform(-shake, shake))
            oy = int(random.uniform(-shake, shake))
        self.frame.fill((0, 0, 0))
        self.frame.blit(self.canvas, (ox, oy))
        if hurt > 0:
            red = pygame.Surface((W, H), pygame.SRCALPHA)
            red.fill((255, 0, 40, int(90 * hurt / 0.35)))
            self.frame.blit(red, (0, 0))
        if crt:
            self.frame.blit(self.scan, (0, 0))
            self.frame.blit(self.vignette, (0, 0))
        sw, sh = screen.get_size()
        if (sw, sh) == (W, H):
            screen.blit(self.frame, (0, 0))
            self.view = (1.0, 0, 0)
            return
        # pygame.SCALED n'est pas toujours appliqué : on met à l'échelle nous-mêmes
        # pour que le redimensionnement et le plein écran n'amputent pas l'image.
        scale = min(sw / W, sh / H)
        dw, dh = max(1, int(W * scale)), max(1, int(H * scale))
        dx, dy = (sw - dw) // 2, (sh - dh) // 2
        screen.fill((0, 0, 0))
        scaled = pygame.transform.smoothscale(self.frame, (dw, dh))
        screen.blit(scaled, (dx, dy))
        self.view = (scale, dx, dy)

    def to_logical(self, pos):
        """Convertit une position fenêtre en coordonnées 1280×720."""
        scale, dx, dy = self.view
        if scale <= 0:
            return pos
        return ((pos[0] - dx) / scale, (pos[1] - dy) / scale)

    # ------------------------------------------------------------ monde
    def draw_arena(self, surf, world, dt):
        self.t += dt
        surf.blit(self.bg, (0, 0))
        # paquets de données qui circulent sur la grille
        for pk in self.packets:
            horiz, idx, pos, spd = pk
            pk[2] = (pos + spd * dt) % 1.0
            if horiz:
                y = ARENA_Y0 + (idx % 16) * 40
                x = ARENA_X0 + pk[2] * (ARENA_X1 - ARENA_X0)
            else:
                x = ARENA_X0 + (idx % 31) * 40
                y = ARENA_Y0 + pk[2] * (ARENA_Y1 - ARENA_Y0)
            self.blit_glow(surf, (70, 30, 140), x, y, 10)
            surf.fill((150, 90, 255), (int(x) - 2, int(y) - 2, 4, 4))
        # noyau central décoratif
        pulse = 0.5 + 0.5 * math.sin(self.t * 2)
        col = scale((80, 40, 160), 0.6 + 0.4 * pulse)
        for k, rr in enumerate((70, 52)):
            pts = regular_poly(ARENA_CX, ARENA_CY, rr, 6, self.t * (0.3 if k else -0.2))
            pygame.draw.polygon(surf, col, pts, 2)
        self.blit_glow(surf, (40, 15, 80), ARENA_CX, ARENA_CY, 90)
        self.text(surf, "NOYAU", self.f_tiny, (110, 80, 190), (ARENA_CX, ARENA_CY))

    def draw_world(self, surf, world, dt, mouse=None, show_cursor=True):
        self.draw_arena(surf, world, dt)
        t = world.time
        # apparitions annoncées
        for s in world.pending:
            k = 1 - s["t"] / s["max"]
            col = ENEMY_TYPES[s["kind"]]["color"]
            if s["kind"] == "boss":
                for i in range(3):
                    rr = 30 + ((k * 3 + i / 3) % 1.0) * 120
                    pygame.draw.circle(surf, scale(C_BOSS, 1 - rr / 150), (int(s["x"]), int(s["y"])), int(rr), 3)
                self.text(surf, "⚠", self.f_icon, C_BOSS, (s["x"], s["y"]), glow=1.0)
            else:
                rr = 26 - 14 * k
                c = col if int(t * 12) % 2 else scale(col, 0.5)
                pygame.draw.circle(surf, c, (int(s["x"]), int(s["y"])), int(rr), 2)
                pygame.draw.line(surf, c, (s["x"] - rr - 6, s["y"]), (s["x"] - rr + 4, s["y"]), 2)
                pygame.draw.line(surf, c, (s["x"] + rr - 4, s["y"]), (s["x"] + rr + 6, s["y"]), 2)
                pygame.draw.line(surf, c, (s["x"], s["y"] - rr - 6), (s["x"], s["y"] - rr + 4), 2)
                pygame.draw.line(surf, c, (s["x"], s["y"] + rr - 4), (s["x"], s["y"] + rr + 6), 2)

        # butin
        for it in world.pickups:
            blink = it["t"] < 3 and int(it["t"] * 8) % 2 == 0
            if blink:
                continue
            if it["kind"] == "bit":
                self.blit_glow(surf, (20, 110, 60), it["x"], it["y"], 11)
                a = t * 4 + it["x"] * 0.1
                pygame.draw.polygon(surf, C_BIT, regular_poly(it["x"], it["y"], 5, 4, a))
            else:
                bob = math.sin(t * 5) * 3
                self.blit_glow(surf, (30, 140, 70), it["x"], it["y"] + bob, 26)
                r = pygame.Rect(0, 0, 22, 22)
                r.center = (int(it["x"]), int(it["y"] + bob))
                pygame.draw.rect(surf, (10, 60, 30), r, border_radius=5)
                pygame.draw.rect(surf, C_BIT, r, 2, border_radius=5)
                pygame.draw.rect(surf, WHITE, (r.centerx - 2, r.y + 5, 4, 12))
                pygame.draw.rect(surf, WHITE, (r.x + 5, r.centery - 2, 12, 4))

        # anneaux d'onde
        for r in world.rings:
            k = r["t"] / r["max"]
            if r["r"] > 1:
                pygame.draw.circle(surf, scale(r["color"], k), (int(r["x"]), int(r["y"])), int(r["r"]), max(1, int(r["w"] * k + 1)))

        # virus
        p = world.player
        for e in world.enemies:
            self.draw_enemy(surf, e, world, p)

        # projectiles ennemis
        for b in world.ebullets:
            self.blit_glow(surf, (150, 30, 100), b["x"], b["y"], b["r"] * 2.6)
            pygame.draw.circle(surf, C_EBULLET, (int(b["x"]), int(b["y"])), int(b["r"]))
            pygame.draw.circle(surf, (255, 220, 240), (int(b["x"]), int(b["y"])), max(2, int(b["r"] * 0.5)))

        # projectiles du joueur
        for b in world.pbullets:
            col = YELLOW if b["crit"] else (170, 250, 255)
            gcol = (120, 100, 20) if b["crit"] else (0, 90, 120)
            self.blit_glow(surf, gcol, b["x"], b["y"], 12)
            pygame.draw.line(surf, col, (b["x"] - b["vx"] * 0.02, b["y"] - b["vy"] * 0.02), (b["x"], b["y"]), 4 if b["crit"] else 3)

        # joueur
        if not world.dead:
            self.draw_player(surf, world, p)

        # particules (additives)
        for q in world.particles:
            k = q[4] / q[5]
            c = scale(q[6], k)
            sz = max(1, int(q[7] * (0.5 + k)))
            surf.fill(c, (int(q[0]), int(q[1]), sz, sz), special_flags=pygame.BLEND_ADD)

        # textes flottants
        for tx in world.texts:
            k = tx["t"] / tx["max"]
            font = self.f_ui if tx["size"] else self.f_small
            self.text(surf, tx["text"], font, tx["color"], (tx["x"], tx["y"]), alpha=int(255 * min(1, k * 2)))

        # réticule
        if show_cursor and mouse is not None and not world.dead:
            mx, my = mouse
            pygame.draw.circle(surf, CYAN, (int(mx), int(my)), 11, 2)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pygame.draw.line(surf, CYAN, (mx + dx * 6, my + dy * 6), (mx + dx * 16, my + dy * 16), 2)
            surf.fill(WHITE, (int(mx) - 1, int(my) - 1, 3, 3))

    def draw_player(self, surf, world, p):
        blink = p.invuln > 0 and int(world.time * 20) % 2 == 0 and not p.dashing
        a = p.angle
        if p.drones:
            for (dx, dy) in world.drone_positions():
                self.blit_glow(surf, (120, 20, 100), dx, dy, 18)
                pygame.draw.polygon(surf, MAGENTA, regular_poly(dx, dy, 8, 4, world.time * 6))
                pygame.draw.polygon(surf, WHITE, regular_poly(dx, dy, 3, 4, world.time * 6))
        if blink:
            return
        self.blit_glow(surf, (0, 90, 120), p.x, p.y, 44 if p.dashing else 34)
        nose = (p.x + math.cos(a) * 20, p.y + math.sin(a) * 20)
        l = (p.x + math.cos(a + 2.45) * 15, p.y + math.sin(a + 2.45) * 15)
        r = (p.x + math.cos(a - 2.45) * 15, p.y + math.sin(a - 2.45) * 15)
        back = (p.x - math.cos(a) * 6, p.y - math.sin(a) * 6)
        pts = [nose, l, back, r]
        pygame.draw.polygon(surf, (0, 40, 60), pts)
        pygame.draw.polygon(surf, WHITE if p.dashing else C_PLAYER, pts, 3)
        pygame.draw.circle(surf, WHITE, (int(p.x), int(p.y)), 3)
        # réacteur
        fl = 6 + 4 * math.sin(world.time * 40)
        tail = (p.x - math.cos(a) * (10 + fl), p.y - math.sin(a) * (10 + fl))
        pygame.draw.line(surf, MAGENTA, back, tail, 3)
        if p.shield > 0:
            pts = regular_poly(p.x, p.y, 27, 6, world.time * 1.5)
            pygame.draw.polygon(surf, (80, 160, 255), pts, 2)
            if p.shield > 1:
                pygame.draw.polygon(surf, (60, 110, 220), regular_poly(p.x, p.y, 32, 6, -world.time), 1)

    def draw_enemy(self, surf, e, world, p):
        col = WHITE if e.flash > 0 else e.color
        k = 1.0
        if e.spawn_anim > 0:
            k = max(0.2, 1 - e.spawn_anim / 0.35)
        r = e.r * k
        x, y = e.x, e.y
        t = world.time
        gl = scale(e.color, 0.6)
        self.blit_glow(surf, gl, x, y, r * 2.6 + 8)
        kind = e.kind
        if kind in ("ver", "fork_mini") and kind == "ver":
            sp = math.hypot(e.vx, e.vy) or 1
            ux, uy = -e.vx / sp, -e.vy / sp
            for i in (3, 2, 1):
                pygame.draw.circle(surf, scale(col, 0.25 + 0.15 * (3 - i)), (int(x + ux * i * 8), int(y + uy * i * 8)), max(2, int(r * (0.75 - i * 0.12))), 2)
            ang = math.atan2(-uy, -ux)
            pts = [(x + math.cos(ang) * r * 1.2, y + math.sin(ang) * r * 1.2),
                   (x + math.cos(ang + 2.4) * r, y + math.sin(ang + 2.4) * r),
                   (x + math.cos(ang - 2.4) * r, y + math.sin(ang - 2.4) * r)]
            pygame.draw.polygon(surf, scale(col, 0.3), pts)
            pygame.draw.polygon(surf, col, pts, 3)
        elif kind == "fork_mini":
            pygame.draw.polygon(surf, col, regular_poly(x, y, r, 6, e.angle * 2), 2)
        elif kind == "forkbomb":
            pygame.draw.polygon(surf, scale(col, 0.2), regular_poly(x, y, r, 6, e.angle))
            pygame.draw.polygon(surf, col, regular_poly(x, y, r, 6, e.angle), 3)
            pygame.draw.polygon(surf, col, regular_poly(x, y, r * 0.5, 6, -e.angle * 1.5), 2)
        elif kind == "trojan":
            pygame.draw.polygon(surf, scale(col, 0.2), regular_poly(x, y, r * 1.2, 4, e.angle * 0.5))
            pygame.draw.polygon(surf, col, regular_poly(x, y, r * 1.2, 4, e.angle * 0.5), 3)
            pygame.draw.polygon(surf, col, regular_poly(x, y, r * 0.6, 4, -e.angle * 0.5 + 0.78), 2)
            if e.hp < e.maxhp:
                w = 36
                pygame.draw.rect(surf, (60, 30, 10), (x - w / 2, y - r - 14, w, 4))
                pygame.draw.rect(surf, col, (x - w / 2, y - r - 14, w * max(0, e.hp / e.maxhp), 4))
        elif kind == "spyware":
            pts = [(x, y - r * 1.3), (x + r, y), (x, y + r * 1.3), (x - r, y)]
            pygame.draw.polygon(surf, scale(col, 0.2), pts)
            pygame.draw.polygon(surf, col, pts, 2)
            ang = math.atan2(p.y - y, p.x - x)
            pygame.draw.circle(surf, col, (int(x), int(y)), int(r * 0.45), 2)
            pygame.draw.circle(surf, WHITE, (int(x + math.cos(ang) * r * 0.22), int(y + math.sin(ang) * r * 0.22)), max(2, int(r * 0.2)))
        elif kind == "ransomware":
            spikes = []
            for i in range(16):
                rr = r * (1.25 if i % 2 == 0 else 0.75)
                a = e.angle * 2 + i * math.tau / 16
                spikes.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
            if e.state == "aim":
                pulse = int(t * 20) % 2
                end = (x + e.charge_dx * 360, y + e.charge_dy * 360)
                self._dashed(surf, (255, 60, 70) if pulse else (140, 30, 40), (x, y), end)
            pygame.draw.polygon(surf, scale(col, 0.25), spikes)
            pygame.draw.polygon(surf, col, spikes, 2)
            self.text(surf, "$", self.f_small, WHITE, (x, y))
        elif kind == "boss":
            self.draw_boss(surf, e, world, p, col)

    def _dashed(self, surf, col, a, b, dash=14):
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1
        n = int(d // dash)
        for i in range(0, n, 2):
            p1 = (a[0] + dx * i / n, a[1] + dy * i / n)
            p2 = (a[0] + dx * (i + 1) / n, a[1] + dy * (i + 1) / n)
            pygame.draw.line(surf, col, p1, p2, 2)

    def draw_boss(self, surf, e, world, p, col):
        x, y, r = e.x, e.y, e.r
        t = world.time
        if e.state == "charge_aim":
            self._dashed(surf, (255, 60, 90) if int(t * 16) % 2 else (130, 20, 50), (x, y), (x + e.charge_dx * 600, y + e.charge_dy * 600), 18)
        self.blit_glow(surf, (120, 10, 60), x, y, r * 3)
        pygame.draw.polygon(surf, scale(col, 0.18), regular_poly(x, y, r, 8, e.angle))
        pygame.draw.polygon(surf, col, regular_poly(x, y, r, 8, e.angle), 3)
        pygame.draw.polygon(surf, scale(col, 0.6), regular_poly(x, y, r * 1.25, 8, -e.angle * 0.7), 1)
        pygame.draw.polygon(surf, MAGENTA, regular_poly(x, y, r * 0.62, 4, -e.angle * 1.6), 3)
        pulse = 0.6 + 0.4 * math.sin(t * (10 if e.hp < e.maxhp * 0.5 else 5))
        self.blit_glow(surf, scale((255, 80, 160), pulse), x, y, r * 0.8)
        ang = math.atan2(p.y - y, p.x - x)
        pygame.draw.circle(surf, WHITE, (int(x), int(y)), int(r * 0.28))
        pygame.draw.circle(surf, (40, 0, 20), (int(x + math.cos(ang) * r * 0.12), int(y + math.sin(ang) * r * 0.12)), int(r * 0.14))

    # ------------------------------------------------------------ HUD
    def hud_slots(self, max_hp, shield_max):
        """Positions horizontales du HUD, compactées si l'intégrité est élevée."""
        step, heart_w, shield_step = 29, 24, 24
        end = 24 + max_hp * step + shield_max * shield_step
        if end > 300:
            step, heart_w, shield_step = 22, 18, 20
            end = 24 + max_hp * step + shield_max * shield_step
        dx0 = max(250, end + 18)
        px0 = dx0 + 150
        # La vague est centrée vers x=700 ; on empêche PURGE de la recouvrir.
        if px0 > 450:
            px0 = 450
            dx0 = min(dx0, 300)
        return dict(step=step, heart_w=heart_w, shield_step=shield_step,
                    dx0=dx0, px0=px0, dash_w=130, purge_w=150)

    def draw_hud(self, surf, world, layout, audio, autofire, fps=None):
        p = world.player
        bar = pygame.Surface((W, 76), pygame.SRCALPHA)
        bar.fill((6, 3, 18, 235))
        surf.blit(bar, (0, 0))
        pygame.draw.line(surf, (90, 30, 160), (0, 76), (W, 76), 2)
        slots = self.hud_slots(p.max_hp, p.shield_max)
        # intégrité
        self.text(surf, "INTÉGRITÉ", self.f_tiny, GREY, (24, 8), "topleft")
        x = 24
        for i in range(p.max_hp):
            r = pygame.Rect(x, 30, slots["heart_w"], 16)
            if i < p.hp:
                c = C_BIT if p.hp > 2 else RED
                self.blit_glow(surf, scale(c, 0.35), r.centerx, r.centery, 16)
                pygame.draw.rect(surf, c, r, border_radius=3)
            else:
                pygame.draw.rect(surf, (60, 40, 80), r, 2, border_radius=3)
            x += slots["step"]
        for i in range(p.shield_max):
            c = (80, 160, 255) if i < p.shield else (40, 50, 90)
            pygame.draw.polygon(surf, c, regular_poly(x + 10, 38, 9, 6, 0.5), 0 if i < p.shield else 2)
            x += slots["shield_step"]
        # dash
        dx0 = slots["dx0"]
        self.text(surf, "DASH", self.f_tiny, GREY, (dx0, 8), "topleft")
        k = 1 - (p.dash_cd / p.dash_cd_max if p.dash_cd_max else 0)
        pygame.draw.rect(surf, (40, 30, 70), (dx0, 32, slots["dash_w"], 12), border_radius=4)
        pygame.draw.rect(surf, CYAN if k >= 1 else (0, 140, 170), (dx0, 32, int(slots["dash_w"] * k), 12), border_radius=4)
        # purge
        px0 = slots["px0"]
        ready = world.purge_charge >= 1
        purge_label = "PURGE [E]"
        if ready and px0 + self.f_tiny.size("PURGE [E]  PRÊTE !")[0] < (W / 2 + 60) - 90:
            purge_label = "PURGE [E]  PRÊTE !"
        self.text(surf, purge_label, self.f_tiny, YELLOW if ready else GREY, (px0, 8), "topleft")
        pygame.draw.rect(surf, (40, 30, 70), (px0, 32, slots["purge_w"], 12), border_radius=4)
        pc = YELLOW if ready and int(world.time * 6) % 2 else (230, 160, 40) if ready else MAGENTA
        pygame.draw.rect(surf, pc, (px0, 32, int(slots["purge_w"] * world.purge_charge), 12), border_radius=4)
        if ready:
            self.blit_glow(surf, (90, 70, 10), px0 + slots["purge_w"] / 2, 38, 40)
        # ligne d'infos (le message « pas de son » reste sur l'écran titre)
        info = "%s · %s  [Tab]     Musique %s [M]     Sons %s [N]     Tir auto %s [F]" % (
            layout, controls.move_label(layout),
            "ON" if audio.music_on else "OFF", "ON" if audio.sfx_on else "OFF", "ON" if autofire else "OFF")
        self.text(surf, info, self.f_tiny, DIM, (24, 52), "topleft")
        # vague
        self.text(surf, "VAGUE %d" % world.wave, self.f_hud, WHITE, (W / 2 + 60, 24), glow=0.6)
        rem = world.remaining()
        self.text(surf, "virus restants : %d" % rem, self.f_tiny, GREY, (W - 24, 52), "topright")
        # combo
        if world.combo >= 2:
            cx = 905
            mult = world.multiplier
            colc = YELLOW if mult > 1 else WHITE
            self.text(surf, "COMBO %d" % world.combo, self.f_tiny, GREY, (cx, 8), "midtop")
            self.text(surf, "×%d" % mult, self.f_hud, colc, (cx, 32), "center", glow=0.8 if mult > 1 else 0)
            w = 90 * max(0, world.combo_timer) / 2.6
            pygame.draw.rect(surf, colc, (cx - 45, 54, int(w), 4))
        # score
        self.text(surf, "SCORE", self.f_tiny, GREY, (W - 24, 8), "topright")
        self.text(surf, fmt_int(world.score), self.f_hud, CYAN, (W - 24, 24), "topright", glow=0.6)
        if fps is not None:
            self.text(surf, "%d IPS" % fps, self.f_tiny, DIM, (W - 168, 52), "topright")
        # boss
        b = world.boss
        if b is not None and not b.dead:
            bw = 560
            x0 = W / 2 - bw / 2
            self.text(surf, "%s  —  NIVEAU %d" % (b.name, b.level), self.f_small, C_BOSS, (W / 2, 104), glow=0.7)
            pygame.draw.rect(surf, (50, 10, 30), (x0, 118, bw, 10), border_radius=4)
            pygame.draw.rect(surf, C_BOSS, (x0, 118, int(bw * max(0, b.hp / b.maxhp)), 10), border_radius=4)
            pygame.draw.rect(surf, (255, 150, 200), (x0, 118, bw, 10), 1, border_radius=4)
        # bannière
        bn = world.banner
        if bn:
            k = bn["t"] / bn["max"]
            a = min(1.0, (1 - k) * 6, k * 4)
            alpha = int(255 * max(0, a))
            y = 300
            band = pygame.Surface((W, 120), pygame.SRCALPHA)
            band.fill((5, 2, 15, int(150 * max(0, a))))
            surf.blit(band, (0, y - 60))
            pygame.draw.line(surf, scale(bn["color"], a), (0, y - 60), (W, y - 60), 2)
            pygame.draw.line(surf, scale(bn["color"], a), (0, y + 60), (W, y + 60), 2)
            self.text(surf, bn["title"], self.f_h1, bn["color"], (W / 2, y - 14), glow=0.8 if alpha > 200 else 0, alpha=alpha)
            if bn["sub"]:
                self.text(surf, bn["sub"], self.f_ui, WHITE, (W / 2, y + 34), alpha=alpha)

    # ------------------------------------------------------------ écrans
    def draw_title_bg(self, surf, dt):
        self.t += dt
        surf.blit(self.title_bg, (0, 0))
        for (x, y, b) in self.stars:
            tw = 0.5 + 0.5 * math.sin(self.t * 2 + b * 20)
            surf.fill(scale((200, 200, 255), 0.3 + 0.6 * tw * b), (x, y, 2, 2))
        # pluie hexadécimale
        for col in self.rain:
            col[1] += col[2] * dt
            if col[1] > 470:
                col[1] = random.uniform(-300, -40)
                col[0] = random.randint(0, W // 22) * 22
            for i in range(8):
                yy = col[1] - i * 22
                if 0 < yy < 440:
                    ch = "0123456789ABCDEF"[(int(self.t * 8) + i + col[0]) % 16]
                    c = scale((90, 40, 160), 1 - i / 8)
                    self.text(surf, ch, self.f_term_s, c, (col[0], yy))
        # sol quadrillé en perspective
        hz = 455
        speed = (self.t * 0.6) % 1.0
        for i in range(14):
            z = (i + 1 - speed)
            yy = hz + (H - hz) * (1.0 / (14 - z + 1)) ** 0.9 * 1.0
            yy = hz + (H - hz) * ((z / 14) ** 2.2)
            pygame.draw.line(surf, scale((255, 40, 200), 0.25 + 0.75 * z / 14), (0, yy), (W, yy), 2)
        for i in range(-12, 13):
            x_bot = 640 + i * 150
            pygame.draw.line(surf, (160, 30, 170), (640 + i * 22, hz), (x_bot, H), 1 if i else 2)
        pygame.draw.line(surf, (255, 90, 230), (0, hz), (W, hz), 2)

    def draw_logo(self, surf, y, sub=True):
        t = self.t
        title = "NOYAU NÉON"
        g = int(t * 7) % 23 == 0
        off = 4 + (6 if g else 0)
        self.text(surf, title, self.f_title, (255, 0, 90), (W / 2 - off, y), glow=0)
        self.text(surf, title, self.f_title, (0, 220, 255), (W / 2 + off, y), glow=0)
        self.text(surf, title, self.f_title, WHITE, (W / 2, y), glow=1.0)
        if g:
            sl = surf.subsurface((0, int(y - 10), W, 14)).copy()
            surf.blit(sl, (random.randint(-25, 25), int(y - 10)))
        if sub:
            line = "> root@noyau:~# ./defense --purge-all"
            n = min(len(line), int(t * 22))
            cur = "_" if int(t * 3) % 2 else " "
            self.text(surf, line[:n] + cur, self.f_term, (120, 255, 160), (W / 2, y + 78))

    def draw_menu_items(self, surf, items, sel, cx, y0, step=46, font=None, width=430):
        font = font or self.f_menu
        rects = []
        for i, label in enumerate(items):
            y = y0 + i * step
            r = pygame.Rect(0, 0, width, step - 8)
            r.center = (cx, y)
            if i == sel:
                hl = pygame.Surface(r.size, pygame.SRCALPHA)
                hl.fill((0, 240, 255, 40))
                surf.blit(hl, r)
                pygame.draw.rect(surf, CYAN, r, 2, border_radius=6)
                self.text(surf, "▶", self.f_sym, CYAN, (r.x + 22, y))
                self.text(surf, "◀", self.f_sym, CYAN, (r.right - 22, y))
                self.text(surf, label, font, WHITE, (cx, y), glow=0.6)
            else:
                self.text(surf, label, font, (170, 175, 215), (cx, y))
            rects.append(r)
        return rects

    def draw_title(self, surf, dt, items, sel, best, layout, audio_note=""):
        self.draw_title_bg(surf, dt)
        self.draw_logo(surf, 120)
        panel = pygame.Rect(0, 0, 500, 330)
        panel.midtop = (W / 2, 238)
        self.panel(surf, panel, MAGENTA, 205)
        rects = self.draw_menu_items(surf, items, sel, W / 2, panel.y + 42, 48)
        if best:
            self.text(surf, "Meilleur score : %s  —  %s (vague %d)" % (fmt_int(best["score"]), best["nom"], best["vague"]),
                      self.f_ui, YELLOW, (W / 2, 610), glow=0.5)
        else:
            self.text(surf, "Aucun score enregistré : à toi d'ouvrir le bal !", self.f_ui, YELLOW, (W / 2, 610))
        hint = "%s / ↑↓ : naviguer     Entrée : valider     Tab : AZERTY / QWERTY     Échap : quitter" % (
            "Z S" if layout == "AZERTY" else "W S")
        self.text(surf, hint, self.f_small, (200, 200, 230), (W / 2, 652))
        self.text(surf, "v1.0  ·  Linux", self.f_tiny, DIM, (W - 16, H - 14), "bottomright")
        if audio_note:
            self.text(surf, audio_note, self.f_tiny, DIM, (16, H - 14), "bottomleft")
        return rects

    def draw_controls(self, surf, dt, layout):
        self.draw_title_bg(surf, dt)
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((4, 2, 12, 150))
        surf.blit(dim, (0, 0))
        self.text(surf, "CONTRÔLES & BESTIAIRE", self.f_h1, CYAN, (W / 2, 52), glow=0.7)
        self.text(surf, "Disposition actuelle : %s  (Tab pour changer)" % layout, self.f_ui, YELLOW, (W / 2, 102))
        left = pygame.Rect(40, 130, 640, 520)
        right = pygame.Rect(700, 130, 540, 520)
        self.panel(surf, left, CYAN, 215)
        self.panel(surf, right, MAGENTA, 215)
        # schéma des touches de déplacement
        up, lf, dn, rt = controls.move_labels(layout)
        cx, cy = 150, 200
        kf = self.f_ui
        for lab, dx, dy in ((up, 0, -1), (lf, -1, 0), (dn, 0, 0), (rt, 1, 0)):
            r = pygame.Rect(0, 0, 44, 40)
            r.center = (cx + dx * 50, cy + 22 + dy * 46)
            pygame.draw.rect(surf, (16, 14, 40), r, border_radius=6)
            pygame.draw.rect(surf, YELLOW, r, 2, border_radius=6)
            self.text(surf, lab, kf, WHITE, r.center)
        self.text(surf, "ou", self.f_small, GREY, (cx + 105, cy + 22))
        cx2 = cx + 210
        for lab, dx, dy in (("↑", 0, -1), ("←", -1, 0), ("↓", 0, 0), ("→", 1, 0)):
            r = pygame.Rect(0, 0, 44, 40)
            r.center = (cx2 + dx * 50, cy + 22 + dy * 46)
            pygame.draw.rect(surf, (16, 14, 40), r, border_radius=6)
            pygame.draw.rect(surf, CYAN, r, 2, border_radius=6)
            self.text(surf, lab, self.f_sym, WHITE, r.center)
        self.text(surf, "Déplacement", self.f_ui, WHITE, (cx2 + 110, cy + 20), "midleft")
        y = 300
        for keys, action in controls.help_lines(layout)[1:]:
            self.keycap(surf, keys, 64, y, self.f_small)
            self.text(surf, action, self.f_small, WHITE, (400, y), "midleft")
            y += 38
        # bestiaire
        self.text(surf, "BESTIAIRE", self.f_h2, MAGENTA, (right.centerx, right.y + 30), glow=0.6)
        bestiary = [
            ("ver", "Ver", "Rapide, fonce sur toi en ondulant."),
            ("forkbomb", "Fork bomb", "Se divise en deux à sa mort."),
            ("trojan", "Cheval de Troie", "Lent et costaud, libère 3 vers."),
            ("spyware", "Spyware", "Garde ses distances et tire."),
            ("ransomware", "Ransomware", "Vise puis charge en ligne droite."),
            ("boss", "Boss (vagues 5, 10…)", "Rootkit, Botnet… salves et charges."),
        ]
        y = right.y + 82
        for kind, name, desc in bestiary:
            col = ENEMY_TYPES[kind]["color"]
            ix = right.x + 40
            self.blit_glow(surf, scale(col, 0.4), ix, y + 8, 24)
            pygame.draw.polygon(surf, col, regular_poly(ix, y + 8, 12, {"ver": 3, "forkbomb": 6, "trojan": 4, "spyware": 4,
                                                                         "ransomware": 8, "boss": 8}[kind], self.t), 2)
            self.text(surf, name, self.f_ui, col, (ix + 32, y - 4), "midleft")
            self.text(surf, desc, self.f_small, (210, 210, 235), (ix + 32, y + 22), "midleft")
            y += 66
        self.text(surf, "Tue vite pour enchaîner les combos (×8 max). Le dash rend invincible !",
                  self.f_small, YELLOW, (W / 2, 674))
        self.text(surf, "Échap / Entrée : retour", self.f_tiny, GREY, (W / 2, 702))

    def draw_scores(self, surf, dt, board, highlight=None):
        self.draw_title_bg(surf, dt)
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((4, 2, 12, 140))
        surf.blit(dim, (0, 0))
        self.text(surf, "MEILLEURS SCORES", self.f_h1, YELLOW, (W / 2, 60), glow=0.8)
        panel = pygame.Rect(0, 0, 900, 520)
        panel.midtop = (W / 2, 110)
        self.panel(surf, panel, YELLOW, 220)
        self.draw_score_table(surf, board, panel, highlight)
        self.text(surf, "Fichier : %s" % board.path, self.f_tiny, DIM, (W / 2, 650))
        self.text(surf, "Échap / Entrée : retour", self.f_small, GREY, (W / 2, 684))

    def draw_score_table(self, surf, board, panel, highlight=None, compact=False):
        cols = [("#", 0.06), ("NOM", 0.13), ("SCORE", 0.47), ("VAGUE", 0.62), ("VIRUS", 0.75), ("DATE", 0.88)]
        if compact:
            cols = [("#", 0.08), ("NOM", 0.18), ("SCORE", 0.72), ("VAGUE", 0.90)]
        y = panel.y + 34
        for name, fx in cols:
            anchor = "midleft" if name == "NOM" else "center"
            self.text(surf, name, self.f_tiny, GREY, (panel.x + panel.w * fx, y), anchor)
        pygame.draw.line(surf, scale(YELLOW, 0.4), (panel.x + 20, y + 16), (panel.right - 20, y + 16), 1)
        y += 44
        step = 40 if not compact else 34
        if not board.entries:
            self.text(surf, "Aucun score pour l'instant.", self.f_ui, GREY, (panel.centerx, y + 60))
        for i, e in enumerate(board.entries):
            col = WHITE
            if highlight is not None and i + 1 == highlight:
                hl = pygame.Rect(panel.x + 14, y - step // 2 + 2, panel.w - 28, step - 4)
                pygame.draw.rect(surf, (60, 50, 10), hl, border_radius=6)
                pygame.draw.rect(surf, YELLOW, hl, 1, border_radius=6)
                col = YELLOW
            elif i == 0:
                col = (255, 240, 170)
            vals = {"#": str(i + 1), "NOM": e["nom"], "SCORE": fmt_int(e["score"]), "VAGUE": str(e["vague"]),
                    "VIRUS": str(e["kills"]), "DATE": e["date"][:10]}
            for name, fx in cols:
                anchor = "midleft" if name == "NOM" else "center"
                f = self.f_ui if name in ("NOM", "SCORE") else self.f_small
                self.text(surf, vals[name], f, col, (panel.x + panel.w * fx, y), anchor)
            y += step

    def draw_pause(self, surf, items, sel, layout):
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((4, 2, 14, 175))
        surf.blit(dim, (0, 0))
        panel = pygame.Rect(0, 0, 540, 520)
        panel.center = (W / 2, H / 2 + 10)
        self.panel(surf, panel, CYAN, 230)
        self.text(surf, "PAUSE", self.f_h1, CYAN, (W / 2, panel.y + 48), glow=0.8)
        self.text(surf, "Processus suspendu — SIGSTOP", self.f_term_s, (120, 255, 160), (W / 2, panel.y + 92))
        rects = self.draw_menu_items(surf, items, sel, W / 2, panel.y + 145, 46, self.f_ui, 450)
        self.text(surf, "Échap / P : reprendre", self.f_tiny, GREY, (W / 2, panel.bottom - 20))
        return rects

    def draw_upgrades(self, surf, world, choices, sel, anim):
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((4, 2, 14, 195))
        surf.blit(dim, (0, 0))
        self.text(surf, "VAGUE %d NETTOYÉE" % world.wave, self.f_h1, C_BIT, (W / 2, 120), glow=0.8)
        self.text(surf, "Choisis un patch de sécurité pour la suite", self.f_ui, WHITE, (W / 2, 172))
        rects = []
        cw, ch = 350, 310
        for i, key in enumerate(choices):
            u = UPGRADES[key]
            lvl = world.player.levels.get(key, 0)
            cx = W / 2 + (i - (len(choices) - 1) / 2) * 390
            k = min(1.0, max(0.0, anim * 3 - i * 0.25))
            yoff = (1 - k) * 60
            r = pygame.Rect(0, 0, cw, ch)
            r.center = (int(cx), int(380 + yoff - (12 if i == sel else 0)))
            selected = i == sel
            col = YELLOW if selected else (120, 90, 200)
            if selected:
                self.blit_glow(surf, (60, 50, 10), r.centerx, r.centery, 230)
            self.panel(surf, r, col, 235, 3 if selected else 2, (14, 8, 34))
            badge = pygame.Rect(r.x + 14, r.y + 14, 36, 36)
            pygame.draw.rect(surf, col, badge, 2, border_radius=6)
            self.text(surf, str(i + 1), self.f_ui, WHITE, badge.center)
            self.text(surf, "Niv. %d → %d" % (lvl, lvl + 1), self.f_tiny, GREY, (r.right - 16, r.y + 32), "midright")
            self.text(surf, u["icone"], self.f_icon, YELLOW if selected else CYAN, (r.centerx, r.y + 100), glow=0.8)
            self.text(surf, u["nom"], self.f_ui, WHITE, (r.centerx, r.y + 172), glow=0.4 if selected else 0)
            yy = r.y + 214
            for line in self.wrap(u["desc"], self.f_small, cw - 40):
                self.text(surf, line, self.f_small, (205, 210, 235), (r.centerx, yy))
                yy += 26
            # pips de niveau
            mx = u["max"]
            px = r.centerx - (mx - 1) * 10
            for j in range(mx):
                c = YELLOW if j < lvl else (C_BIT if j == lvl else (60, 50, 90))
                pygame.draw.circle(surf, c, (int(px + j * 20), r.bottom - 22), 5, 0 if j <= lvl else 1)
            rects.append(r)
        self.text(surf, "1 / 2 / 3   ou   ← → + Entrée   ou   clic", self.f_small, GREY, (W / 2, 590))
        p = world.player
        stat = "Intégrité %d/%d   ·   Cadence %.1f/s   ·   Dégâts ×%.2f   ·   Projectiles %d   ·   Score %s" % (
            p.hp, p.max_hp, p.fire_rate, p.damage, p.multishot, fmt_int(world.score))
        self.text(surf, stat, self.f_small, (150, 160, 200), (W / 2, 628))
        return rects

    def draw_gameover(self, surf, world, board, entering, name, rank, t):
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((14, 0, 8, 205))
        surf.blit(dim, (0, 0))
        off = 3 if int(t * 10) % 7 == 0 else 0
        self.text(surf, "SYSTÈME COMPROMIS", self.f_h1, (0, 200, 255), (W / 2 + off + 3, 70))
        self.text(surf, "SYSTÈME COMPROMIS", self.f_h1, RED, (W / 2 - off, 70), glow=0.9)
        self.text(surf, "kernel panic — not syncing: virus overload", self.f_term, (255, 140, 150), (W / 2, 118))
        left = pygame.Rect(60, 160, 500, 460)
        right = pygame.Rect(600, 160, 620, 460)
        self.panel(surf, left, RED, 225)
        self.panel(surf, right, YELLOW, 225)
        self.text(surf, "RAPPORT D'INCIDENT", self.f_h2, RED, (left.centerx, left.y + 32), glow=0.5)
        stats = [
            ("Score", fmt_int(world.score)),
            ("Vague atteinte", str(world.wave)),
            ("Virus éliminés", str(world.kills)),
            ("Combo max", "%d  (×%d)" % (world.max_combo, min(8, 1 + world.max_combo // 8))),
            ("Précision", "%d %%" % round(world.accuracy * 100)),
            ("Boss vaincus", str(world.bosses_killed)),
            ("Purges lancées", str(world.purges)),
            ("Temps de survie", fmt_time(world.time)),
        ]
        y = left.y + 84
        for k, v in stats:
            self.text(surf, k, self.f_ui, (200, 200, 225), (left.x + 30, y), "midleft")
            self.text(surf, v, self.f_ui, WHITE if k != "Score" else CYAN, (left.right - 30, y), "midright",
                      glow=0.5 if k == "Score" else 0)
            y += 46
        if entering:
            self.text(surf, "NOUVEAU RECORD !", self.f_h2, YELLOW, (right.centerx, right.y + 40), glow=0.9)
            self.text(surf, "Tu entres dans le top 10. Entre ton nom :", self.f_ui, WHITE, (right.centerx, right.y + 96))
            box = pygame.Rect(0, 0, 400, 60)
            box.center = (right.centerx, right.y + 170)
            pygame.draw.rect(surf, (20, 14, 40), box, border_radius=8)
            pygame.draw.rect(surf, YELLOW, box, 2, border_radius=8)
            cur = "_" if int(t * 3) % 2 else " "
            self.text(surf, name + cur, self.f_h2, WHITE, box.center, glow=0.5)
            self.text(surf, "12 caractères max · Retour arrière pour effacer", self.f_small, GREY, (right.centerx, right.y + 230))
            self.text(surf, "Entrée : enregistrer", self.f_ui, C_BIT, (right.centerx, right.y + 280))
        else:
            self.text(surf, "MEILLEURS SCORES", self.f_h2, YELLOW, (right.centerx, right.y + 32), glow=0.5)
            inner = pygame.Rect(right.x, right.y + 30, right.w, right.h - 30)
            self.draw_score_table(surf, board, inner, rank, compact=True)
        if not entering:
            self.text(surf, "Entrée : rejouer      Échap : menu principal", self.f_ui, WHITE, (W / 2, 662), glow=0.4)
        if board.error:
            self.text(surf, "Attention : " + board.error, self.f_tiny, RED, (W / 2, 698))
