"""Audio 100 % procédural (synthèse numpy) : effets sonores + musique synthwave.

Si aucun périphérique audio n'est disponible (serveur, Xvfb, pas de carte son,
numpy absent…), le jeu bascule silencieusement en mode muet : jamais de crash."""
import math
import time

try:
    import numpy as np
except Exception:  # pragma: no cover - numpy absent
    np = None

import pygame

RATE = 44100


# ---------------------------------------------------------------- synthèse
def _t(dur):
    return np.arange(int(RATE * dur)) / RATE


def _phase(freq, n):
    f = np.broadcast_to(np.asarray(freq, dtype=np.float64), (n,))
    return np.cumsum(f) / RATE


def osc(kind, freq, dur):
    n = int(RATE * dur)
    ph = _phase(freq, n)
    if kind == "sine":
        return np.sin(math.tau * ph)
    if kind == "square":
        return np.sign(np.sin(math.tau * ph)) * 0.8
    if kind == "pulse":
        return np.where((ph % 1.0) < 0.25, 0.8, -0.8)
    if kind == "saw":
        return 2.0 * (ph % 1.0) - 1.0
    if kind == "tri":
        return 2.0 * np.abs(2.0 * (ph % 1.0) - 1.0) - 1.0
    if kind == "noise":
        return np.random.default_rng(7).uniform(-1, 1, n)
    raise ValueError(kind)


def sweep(f0, f1, dur, curve=1.0):
    x = np.linspace(0, 1, int(RATE * dur)) ** curve
    return f0 * (f1 / f0) ** x


def env(n, a=0.005, d=0.1, s=0.0, r=0.05):
    """Enveloppe ADSR simple (durées en secondes)."""
    out = np.full(n, float(s))
    ia = min(int(a * RATE), n)
    out[:ia] = np.linspace(0, 1, ia, endpoint=False)
    idd = min(int(d * RATE), n - ia)
    out[ia:ia + idd] = np.linspace(1, s, idd)
    ir = min(int(r * RATE), n)
    if ir:
        out[n - ir:] *= np.linspace(1, 0, ir)
    return out


def decay(n, rate):
    return np.exp(-np.arange(n) / RATE * rate)


def lowpass(x, k=8):
    if k <= 1:
        return x
    kern = np.ones(k) / k
    return np.convolve(x, kern, mode="same")


def highpass(x):
    return np.diff(x, prepend=0.0)


def pad_to(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x))])


def mix(*parts):
    n = max(len(p) for p in parts)
    return sum(pad_to(p, n) for p in parts)


def make_sfx():
    S = {}
    n = lambda d: int(RATE * d)
    # tir : blip laser descendant
    d = 0.075
    S["shoot"] = osc("pulse", sweep(1500, 420, d), d) * decay(n(d), 40) * 0.22
    # impact
    d = 0.06
    S["hit"] = (osc("square", sweep(420, 180, d), d) * 0.5 + lowpass(osc("noise", 0, d), 3) * 0.5) * decay(n(d), 50) * 0.25
    # explosion
    d = 0.5
    S["explode"] = (lowpass(osc("noise", 0, d), 10) * 0.9 + osc("sine", sweep(160, 40, d), d) * 0.6) * decay(n(d), 9) * 0.45
    d = 1.3
    S["explode_big"] = (lowpass(osc("noise", 0, d), 18) * 1.0 + osc("sine", sweep(110, 28, d), d) * 0.8
                        + osc("square", sweep(220, 40, d), d) * 0.15) * decay(n(d), 3.2) * 0.6
    S["boss_down"] = S["explode_big"]
    # dash : souffle filtré montant
    d = 0.2
    sw = osc("noise", 0, d) * np.sin(np.linspace(0, math.pi, n(d)))
    S["dash"] = (lowpass(sw, 4) * 0.5 + osc("sine", sweep(300, 900, d), d) * 0.2) * 0.4
    # octet collecté
    d = 0.05
    S["pickup"] = np.concatenate([osc("square", 1320, d), osc("square", 1980, d)]) * env(n(2 * d), 0.002, 0.08) * 0.13
    # soin
    notes = [523.25, 659.25, 783.99, 1046.5]
    S["heal"] = np.concatenate([osc("tri", f, 0.07) * decay(n(0.07), 12) for f in notes]) * 0.35
    # amélioration
    notes = [261.63, 329.63, 392.0, 523.25, 659.25, 783.99]
    S["upgrade"] = np.concatenate([osc("square", f, 0.06) * decay(n(0.06), 10) for f in notes]) * 0.22
    S["wave_clear"] = np.concatenate([osc("pulse", f, 0.09) * decay(n(0.09), 8) for f in [392, 523.25, 659.25, 1046.5]]) * 0.25
    S["wave_start"] = np.concatenate([osc("pulse", f, 0.08) * decay(n(0.08), 10) for f in [440, 660]]) * 0.18
    S["combo"] = np.concatenate([osc("square", f, 0.045) for f in [988, 1319, 1760]]) * 0.12
    # alerte boss : sirène
    d = 1.6
    tt = _t(d)
    f = np.where((tt * 3.0) % 1.0 < 0.5, 620.0, 880.0)
    S["boss_alert"] = osc("square", f, d) * 0.22 * np.minimum(1, (d - tt) * 4)
    S["boss_spawn"] = (osc("saw", sweep(60, 30, 1.0), 1.0) * 0.6 + lowpass(osc("noise", 0, 1.0), 20) * 0.5) * decay(n(1.0), 3) * 0.5
    S["boss_shoot"] = osc("square", sweep(300, 120, 0.15), 0.15) * decay(n(0.15), 18) * 0.2
    S["summon"] = osc("tri", sweep(200, 800, 0.3), 0.3) * decay(n(0.3), 6) * 0.3
    S["charge"] = osc("saw", sweep(150, 600, 0.4), 0.4) * np.linspace(0.1, 1, n(0.4)) * 0.16
    # dégâts subis
    d = 0.35
    S["hurt"] = (osc("saw", sweep(300, 70, d), d) * 0.6 + lowpass(osc("noise", 0, d), 4) * 0.4) * decay(n(d), 9) * 0.45
    S["shield"] = osc("sine", sweep(1800, 900, 0.25), 0.25) * decay(n(0.25), 12) * 0.35
    S["shield_up"] = osc("sine", sweep(600, 1400, 0.15), 0.15) * decay(n(0.15), 10) * 0.2
    d = 1.0
    S["purge"] = (osc("sine", sweep(90, 30, d), d) * 0.9 + lowpass(osc("noise", 0, d), 6) * 0.5
                  + osc("saw", sweep(2000, 100, d, 0.5), d) * 0.15) * decay(n(d), 3.5) * 0.6
    S["enemy_shoot"] = osc("square", sweep(700, 300, 0.08), 0.08) * decay(n(0.08), 25) * 0.09
    # game over : mélodie descendante
    notes = [523.25, 466.16, 415.3, 392.0, 311.13, 261.63]
    S["gameover"] = np.concatenate([osc("square", f, 0.16) * env(n(0.16), 0.005, 0.1, 0.5, 0.05) for f in notes]
                                   + [osc("square", 130.8, 0.6) * decay(n(0.6), 3)]) * 0.25
    S["menu_move"] = osc("square", 880, 0.035) * decay(n(0.035), 60) * 0.12
    S["menu_ok"] = np.concatenate([osc("square", 660, 0.04), osc("square", 1320, 0.07)]) * decay(n(0.11), 18) * 0.18
    S["pause"] = osc("tri", sweep(800, 400, 0.12), 0.12) * decay(n(0.12), 10) * 0.25
    return S


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def make_music(bpm=112, bars=8):
    """Boucle synthwave : basse en croches, arpège, nappes, batterie."""
    beat = 60.0 / bpm
    total = int(RATE * beat * 4 * bars)
    out = np.zeros(total)
    step = beat / 4  # double-croche
    # Am  F  C  G  (2 mesures chacun)
    chords = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]

    def put(sig, t0, gain=1.0):
        i = int(t0 * RATE)
        if i >= total:
            return
        j = min(total, i + len(sig))
        out[i:j] += sig[:j - i] * gain

    for bar in range(bars):
        root, notes = chords[(bar // 2) % 4]
        t_bar = bar * beat * 4
        # basse : croches octaviées
        for k in range(8):
            f = midi(root - 12 + (12 if k % 2 else 0))
            d = beat / 2 * 0.95
            sig = lowpass(osc("saw", f, d), 6) * env(int(RATE * d), 0.004, 0.12, 0.5, 0.03)
            put(sig, t_bar + k * beat / 2, 0.30)
        # arpège en double-croches
        seq = [0, 1, 2, 1, 0, 2, 1, 2]
        for k in range(16):
            m = notes[seq[k % 8]] + 12 + (12 if (k // 8 + bar) % 2 else 0)
            d = step * 0.9
            sig = osc("pulse", midi(m), d) * decay(int(RATE * d), 14)
            put(sig, t_bar + k * step, 0.085)
            put(sig, t_bar + k * step + beat * 0.75, 0.03)  # écho
        # nappe (pad) désaccordée
        if bar % 2 == 0:
            d = beat * 8
            pad = sum(osc("saw", midi(m) * det, d) for m in notes for det in (0.997, 1.003))
            pad = lowpass(lowpass(pad, 24), 24) * env(int(RATE * d), 0.6, 0.5, 0.7, 1.0)
            put(pad, t_bar, 0.035)
        # batterie
        for b in range(4):
            tb = t_bar + b * beat
            kick = osc("sine", sweep(150, 42, 0.22), 0.22) * decay(int(RATE * 0.22), 16)
            if b in (0, 2):
                put(kick, tb, 0.55)
            if b in (1, 3):
                sn = lowpass(osc("noise", 0, 0.2), 2) * decay(int(RATE * 0.2), 20) + osc("tri", 190, 0.2) * decay(int(RATE * 0.2), 30) * 0.5
                put(sn, tb, 0.22)
            for h in range(2):
                hat = highpass(osc("noise", 0, 0.05)) * decay(int(RATE * 0.05), 70)
                put(hat, tb + h * beat / 2, 0.06 if h else 0.04)
        if bar == bars - 1:  # roulement de fin de boucle
            for k in range(4):
                sn = lowpass(osc("noise", 0, 0.12), 2) * decay(int(RATE * 0.12), 25)
                put(sn, t_bar + 3 * beat + k * step, 0.12 + 0.03 * k)
    peak = np.max(np.abs(out)) or 1.0
    return out / peak * 0.55


def to_sound(sig):
    """Convertit un signal mono float en pygame.mixer.Sound au format du mixer."""
    init = pygame.mixer.get_init()
    if not init:
        raise RuntimeError("mixer non initialisé")
    freq, fmt, channels = init
    sig = np.clip(sig, -1.0, 1.0)
    if freq != RATE:  # rééchantillonnage linéaire
        n_out = int(len(sig) * freq / RATE)
        sig = np.interp(np.linspace(0, len(sig) - 1, n_out), np.arange(len(sig)), sig)
    if fmt == -16:
        data = (sig * 32767).astype(np.int16)
    elif fmt == 16:
        data = ((sig + 1) * 32767.5).astype(np.uint16)
    elif fmt == 8:
        data = ((sig + 1) * 127.5).astype(np.uint8)
    elif fmt == -8:
        data = (sig * 127).astype(np.int8)
    elif fmt == 32:
        data = sig.astype(np.float32)
    else:
        data = (sig * 2147483647).astype(np.int32)
    if channels > 1:
        data = np.ascontiguousarray(np.repeat(data[:, None], channels, axis=1))
    return pygame.sndarray.make_sound(data)


class Audio:
    THROTTLE = {"shoot": 0.055, "hit": 0.04, "pickup": 0.035, "explode": 0.03, "enemy_shoot": 0.09, "boss_shoot": 0.1}

    def __init__(self, enabled=True, music_on=True, sfx_on=True):
        self.ok = False
        self.music_on = music_on
        self.sfx_on = sfx_on
        self.reason = ""
        self.sounds = {}
        self.music = None
        self.music_ch = None
        self._last = {}
        if not enabled:
            self.reason = "audio désactivé (--muet)"
            return
        if np is None:
            self.reason = "numpy absent : jeu sans son"
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE, size=-16, channels=2, buffer=1024)
            t0 = time.time()
            for name, sig in make_sfx().items():
                self.sounds[name] = to_sound(sig)
            self.music = to_sound(make_music())
            pygame.mixer.set_num_channels(32)
            pygame.mixer.set_reserved(1)
            self.music_ch = pygame.mixer.Channel(0)
            self.ok = True
            self.gen_time = time.time() - t0
        except Exception as ex:
            self.reason = "pas de périphérique audio (%s) : jeu sans son" % (str(ex)[:60] or type(ex).__name__)
            self.ok = False
            self.sounds = {}
            self.music = None
            try:
                pygame.mixer.quit()
            except Exception:
                pass

    @property
    def status(self):
        return "actif" if self.ok else "muet"

    def play(self, name, volume=1.0):
        if not (self.ok and self.sfx_on):
            return False
        s = self.sounds.get(name)
        if s is None:
            return False
        now = time.monotonic()
        thr = self.THROTTLE.get(name, 0.0)
        if thr and now - self._last.get(name, -1.0) < thr:
            return False
        self._last[name] = now
        try:
            ch = s.play()
            if ch is not None and volume != 1.0:
                ch.set_volume(volume)
            return True
        except Exception:
            return False

    def start_music(self):
        if self.ok and self.music_on and self.music_ch is not None:
            try:
                if not self.music_ch.get_busy():
                    self.music_ch.play(self.music, loops=-1, fade_ms=800)
                self.music_ch.set_volume(0.8)
            except Exception:
                pass

    def set_music(self, on):
        self.music_on = on
        if not self.ok or self.music_ch is None:
            return
        try:
            if on:
                self.start_music()
            else:
                self.music_ch.stop()
        except Exception:
            pass

    def toggle_music(self):
        self.set_music(not self.music_on)
        return self.music_on

    def toggle_sfx(self):
        self.sfx_on = not self.sfx_on
        return self.sfx_on

    def duck(self, on):
        """Baisse la musique (pause / menus)."""
        if self.ok and self.music_ch is not None:
            try:
                self.music_ch.set_volume(0.35 if on else 0.8)
            except Exception:
                pass
