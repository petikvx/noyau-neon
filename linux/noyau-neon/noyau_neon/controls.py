"""Gestion des contrôles AZERTY / QWERTY / flèches.

Principe : on accepte TOUJOURS ZQSD + WASD + flèches, à la fois par code de
touche (keycode, dépend de la disposition) et par scancode (position
physique). La disposition choisie ne sert qu'à afficher les bonnes touches."""
import pygame

LAYOUTS = ("AZERTY", "QWERTY")

UP_KEYS = {pygame.K_z, pygame.K_w, pygame.K_UP}
DOWN_KEYS = {pygame.K_s, pygame.K_DOWN}
LEFT_KEYS = {pygame.K_q, pygame.K_a, pygame.K_LEFT}
RIGHT_KEYS = {pygame.K_d, pygame.K_RIGHT}

# Scancodes = position physique (disposition US de référence) :
# la touche « W » physique est le « Z » d'un clavier AZERTY, etc.
UP_SC = {pygame.KSCAN_W, pygame.KSCAN_UP}
DOWN_SC = {pygame.KSCAN_S, pygame.KSCAN_DOWN}
LEFT_SC = {pygame.KSCAN_A, pygame.KSCAN_LEFT}
RIGHT_SC = {pygame.KSCAN_D, pygame.KSCAN_RIGHT}

DASH_KEYS = {pygame.K_SPACE, pygame.K_LSHIFT, pygame.K_RSHIFT}
PURGE_KEYS = {pygame.K_e}
PAUSE_KEYS = {pygame.K_ESCAPE, pygame.K_p}
CONFIRM_KEYS = {pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE}

# Touches 1/2/3 : sur AZERTY sans Maj, la touche « 1 » envoie « & », « 2 » → « é », « 3 » → « " ».
DIGIT_SC = {pygame.KSCAN_1: 0, pygame.KSCAN_2: 1, pygame.KSCAN_3: 2,
            pygame.KSCAN_KP_1: 0, pygame.KSCAN_KP_2: 1, pygame.KSCAN_KP_3: 2}
DIGIT_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
              pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2,
              pygame.K_AMPERSAND: 0, pygame.K_QUOTEDBL: 2}
if hasattr(pygame, "K_WORLD_73"):
    DIGIT_KEYS[pygame.K_WORLD_73] = 1  # « é » sur certaines versions de SDL
# keycode Unicode de « é » (SDL utilise le point de code)
DIGIT_KEYS[0xE9] = 1


def move_vector(keys, scancodes=()):
    """Renvoie (dx, dy) dans [-1, 1] depuis les touches maintenues."""
    up = bool(keys & UP_KEYS) or bool(set(scancodes) & UP_SC)
    down = bool(keys & DOWN_KEYS) or bool(set(scancodes) & DOWN_SC)
    left = bool(keys & LEFT_KEYS) or bool(set(scancodes) & LEFT_SC)
    right = bool(keys & RIGHT_KEYS) or bool(set(scancodes) & RIGHT_SC)
    dx = (1 if right else 0) - (1 if left else 0)
    dy = (1 if down else 0) - (1 if up else 0)
    if dx and dy:
        return dx * 0.7071, dy * 0.7071
    return float(dx), float(dy)


def digit_index(key, scancode):
    if scancode in DIGIT_SC:
        return DIGIT_SC[scancode]
    return DIGIT_KEYS.get(key)


def is_up(ev):
    return ev.key in UP_KEYS or getattr(ev, "scancode", None) in UP_SC


def is_down(ev):
    return ev.key in DOWN_KEYS or getattr(ev, "scancode", None) in DOWN_SC


def is_left(ev):
    return ev.key in LEFT_KEYS or getattr(ev, "scancode", None) in LEFT_SC


def is_right(ev):
    return ev.key in RIGHT_KEYS or getattr(ev, "scancode", None) in RIGHT_SC


def move_labels(layout):
    """Étiquettes (haut, gauche, bas, droite) selon la disposition."""
    if layout == "QWERTY":
        return ("W", "A", "S", "D")
    return ("Z", "Q", "S", "D")


def move_label(layout):
    return "".join(move_labels(layout))


def other_layout(layout):
    return "QWERTY" if layout == "AZERTY" else "AZERTY"


def guess_layout():
    """Devine la disposition à partir de la locale système (fr → AZERTY)."""
    import os
    for var in ("LC_ALL", "LC_CTYPE", "LANG"):
        v = os.environ.get(var, "")
        if v:
            low = v.lower()
            if low.startswith(("fr", "be")) or low in ("c", "posix") or low.startswith(("c.", "posix.")):
                return "AZERTY"
            return "QWERTY"
    return "AZERTY"


def help_lines(layout):
    """Lignes (touches, action) pour l'écran d'aide."""
    return [
        (move_label(layout) + "  /  Flèches", "Se déplacer"),
        ("Souris", "Viser"),
        ("Clic gauche (maintenu)", "Tirer"),
        ("Espace  /  Maj  /  Clic droit", "Dash (invincible)"),
        ("E  /  Clic molette", "PURGE (jauge pleine)"),
        ("F", "Tir auto (jouer au clavier seul)"),
        ("Échap  /  P", "Pause"),
        ("Tab", "Basculer AZERTY / QWERTY"),
        ("M  /  N", "Musique  /  Effets sonores"),
        ("C  /  F11", "Effet CRT  /  Plein écran"),
    ]
