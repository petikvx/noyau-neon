"""Logique pure du jeu (aucune dépendance à pygame) : joueur, virus, vagues,
boss, améliorations, combos, collisions. Testable sans affichage."""
import math
import random

ARENA_X0, ARENA_Y0, ARENA_X1, ARENA_Y1 = 24, 84, 1256, 700
ARENA_CX = (ARENA_X0 + ARENA_X1) / 2
ARENA_CY = (ARENA_Y0 + ARENA_Y1) / 2

C_PLAYER = (0, 240, 255)
C_WORM = (80, 255, 140)
C_TROJAN = (255, 160, 40)
C_SPY = (190, 110, 255)
C_FORK = (255, 80, 200)
C_RANSOM = (255, 60, 70)
C_BOSS = (255, 40, 120)
C_EBULLET = (255, 70, 160)
C_BIT = (90, 255, 160)

BOSS_NAMES = ["ROOTKIT", "BOTNET HYDRA", "ZERO-DAY", "VER DE MORRIS"]

ENEMY_TYPES = {
    "ver":        dict(nom="Ver",           hp=2.0,  speed=150, r=11, score=10, color=C_WORM),
    "fork_mini":  dict(nom="Fork",          hp=1.0,  speed=185, r=8,  score=5,  color=C_FORK),
    "forkbomb":   dict(nom="Fork bomb",     hp=4.0,  speed=95,  r=16, score=25, color=C_FORK),
    "trojan":     dict(nom="Cheval de Troie", hp=9.0, speed=68, r=21, score=45, color=C_TROJAN),
    "spyware":    dict(nom="Spyware",       hp=3.0,  speed=115, r=13, score=30, color=C_SPY),
    "ransomware": dict(nom="Ransomware",    hp=5.0,  speed=85,  r=15, score=50, color=C_RANSOM),
    "boss":       dict(nom="Boss",          hp=150.0, speed=70, r=46, score=2500, color=C_BOSS),
}

UPGRADES = {
    "cadence":     dict(nom="Overclock",            desc="Cadence de tir +22 %", max=6, icone="»"),
    "degats":      dict(nom="Payload renforcé",     desc="Dégâts des projectiles +30 %", max=6, icone="✦"),
    "multitir":    dict(nom="Multi-thread",         desc="+1 projectile tiré en éventail", max=4, icone="⋔"),
    "perforation": dict(nom="Perforation",          desc="Les projectiles traversent un ennemi de plus", max=3, icone="➶"),
    "vitesse":     dict(nom="Bus rapide",           desc="Vitesse de déplacement +12 %", max=4, icone="➤"),
    "integrite":   dict(nom="Redondance RAID",      desc="Intégrité max +1 et réparation complète", max=4, icone="♥"),
    "dash":        dict(nom="Saut de contexte",     desc="Recharge du dash 22 % plus rapide", max=3, icone="⚡"),
    "bouclier":    dict(nom="Pare-feu",             desc="Bouclier qui absorbe un coup et se recharge", max=3, icone="⬡"),
    "ricochet":    dict(nom="Ricochet",             desc="Les projectiles rebondissent sur les murs", max=2, icone="↯"),
    "drone":       dict(nom="Daemon orbital",       desc="Un drone en orbite qui détruit virus et tirs", max=3, icone="◎"),
    "critique":    dict(nom="Exploit critique",     desc="+10 % de chance de coup critique (×2,5)", max=4, icone="✸"),
    "aimant":      dict(nom="Aimant à octets",      desc="Rayon de collecte des octets +60 %", max=3, icone="⊕"),
    "purge":       dict(nom="Antivirus heuristique", desc="La jauge de PURGE se remplit 35 % plus vite", max=3, icone="☢"),
}

COMBO_WINDOW = 2.6


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def dist2(ax, ay, bx, by):
    dx = ax - bx
    dy = ay - by
    return dx * dx + dy * dy


def combo_multiplier(combo):
    return min(8, 1 + combo // 8)


class Input:
    """État d'entrée abstrait pour une frame (rempli par l'application)."""

    def __init__(self, move=(0.0, 0.0), aim=(ARENA_CX, ARENA_CY), firing=False, dash=False, purge=False):
        self.move = move
        self.aim = aim
        self.firing = firing
        self.dash = dash
        self.purge = purge


class Player:
    def __init__(self):
        self.x = ARENA_CX
        self.y = ARENA_CY + 120
        self.r = 13
        self.base_speed = 290.0
        self.speed_mult = 1.0
        self.max_hp = 5
        self.hp = 5
        self.invuln = 0.0
        self.dash_cd_max = 1.1
        self.dash_cd = 0.0
        self.dash_time = 0.0
        self.dash_dx = 0.0
        self.dash_dy = -1.0
        self.fire_rate = 6.5
        self.fire_cd = 0.0
        self.damage = 1.0
        self.bullet_speed = 780.0
        self.multishot = 1
        self.pierce = 0
        self.bounce = 0
        self.shield_max = 0
        self.shield = 0
        self.shield_timer = 0.0
        self.shield_regen = 9.0
        self.crit = 0.05
        self.magnet = 95.0
        self.drones = 0
        self.purge_rate = 1.0
        self.angle = -math.pi / 2
        self.levels = {}
        self.vx = 0.0
        self.vy = 0.0

    @property
    def speed(self):
        return self.base_speed * self.speed_mult

    @property
    def dashing(self):
        return self.dash_time > 0

    @property
    def invulnerable(self):
        return self.invuln > 0 or self.dash_time > 0


class Enemy:
    _next_id = 0

    def __init__(self, kind, x, y, hp_mult=1.0, speed_mult=1.0, level=1):
        t = ENEMY_TYPES[kind]
        Enemy._next_id += 1
        self.id = Enemy._next_id
        self.kind = kind
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.r = t["r"]
        self.maxhp = t["hp"] * hp_mult
        self.speed = t["speed"] * speed_mult
        self.score = t["score"]
        self.color = t["color"]
        self.level = level
        if kind == "boss":
            self.maxhp = t["hp"] * (1 + 0.65 * (level - 1)) * (1 + 0.05 * (hp_mult - 1) * 10)
            self.score = t["score"] * level
            self.name = BOSS_NAMES[(level - 1) % len(BOSS_NAMES)]
        else:
            self.name = t["nom"]
        self.hp = self.maxhp
        self.flash = 0.0
        self.state = "idle" if kind == "boss" else "chase"
        self.timer = 1.6 if kind == "boss" else random.uniform(0.8, 2.0)
        self.sub = 0.0
        self.count = 0
        self.spin = 0.0
        self.cycle = 0
        self.seed = random.uniform(0, 100)
        self.drone_cd = 0.0
        self.dead = False
        self.spawn_anim = 0.35
        self.charge_dx = 0.0
        self.charge_dy = 0.0
        self.angle = 0.0


class World:
    def __init__(self, seed=None, start_wave=1):
        self.rng = random.Random(seed)
        self.player = Player()
        self.enemies = []
        self.pbullets = []
        self.ebullets = []
        self.pickups = []
        self.particles = []
        self.texts = []
        self.rings = []
        self.pending = []
        self.events = []
        self.shake = 0.0
        self.hurt_flash = 0.0
        self.time = 0.0
        self.score = 0
        self.combo = 0
        self.combo_timer = 0.0
        self.max_combo = 0
        self.kills = 0
        self.shots = 0
        self.hits = 0
        self.bosses_killed = 0
        self.damage_taken = 0
        self.purge_charge = 0.0
        self.purges = 0
        self.wave = 0
        self.wave_queue = []
        self.spawn_timer = 0.0
        self.wave_state = "intro"
        self.state_timer = 0.0
        self.banner = None
        self.upgrade_ready = False
        self.game_over = False
        self.dead = False
        self.dead_timer = 0.0
        self.drone_angle = 0.0
        self.boss = None
        self.start_wave(start_wave)

    # ------------------------------------------------------------ utilitaires
    def emit(self, name):
        self.events.append(name)

    def pop_events(self):
        ev = self.events
        self.events = []
        return ev

    @property
    def multiplier(self):
        return combo_multiplier(self.combo)

    @property
    def accuracy(self):
        return (self.hits / self.shots) if self.shots else 0.0

    def set_banner(self, title, sub="", duration=2.0, color=(0, 240, 255)):
        self.banner = dict(title=title, sub=sub, t=duration, max=duration, color=color)

    # ------------------------------------------------------------ vagues
    def unlocked(self, n):
        kinds = [("ver", 5)]
        if n >= 2:
            kinds.append(("forkbomb", 3))
        if n >= 3:
            kinds.append(("trojan", 2))
        if n >= 4:
            kinds.append(("spyware", 2))
        if n >= 6:
            kinds.append(("ransomware", 2))
        return kinds

    def pick_kind(self, n):
        kinds = self.unlocked(n)
        tot = sum(w for _, w in kinds)
        x = self.rng.uniform(0, tot)
        for k, w in kinds:
            x -= w
            if x <= 0:
                return k
        return kinds[-1][0]

    def is_boss_wave(self, n):
        return n % 5 == 0

    def build_wave(self, n):
        q = []
        if self.is_boss_wave(n):
            q.append("boss")
            for _ in range(4 + n // 2):
                q.append(self.pick_kind(n))
        else:
            count = 8 + int(n * 3.2)
            for _ in range(count):
                q.append(self.pick_kind(n))
        return q

    def start_wave(self, n):
        self.wave = n
        self.wave_queue = self.build_wave(n)
        self.wave_state = "intro"
        self.state_timer = 1.6
        self.upgrade_ready = False
        self.spawn_timer = 0.4
        if self.is_boss_wave(n):
            lvl = n // 5
            self.set_banner("VAGUE %d" % n, "ALERTE : %s DÉTECTÉ" % BOSS_NAMES[(lvl - 1) % len(BOSS_NAMES)], 2.2, C_BOSS)
            self.emit("boss_alert")
        else:
            self.set_banner("VAGUE %d" % n, "Infection entrante — protège le noyau", 1.8)
            self.emit("wave_start")

    @property
    def hp_mult(self):
        return 1 + 0.15 * (self.wave - 1)

    @property
    def speed_mult(self):
        return 1 + min(0.4, 0.025 * (self.wave - 1))

    def remaining(self):
        return len(self.wave_queue) + len(self.pending) + sum(1 for e in self.enemies if not e.dead)

    def spawn_point(self, min_dist=260):
        p = self.player
        for _ in range(40):
            x = self.rng.uniform(ARENA_X0 + 40, ARENA_X1 - 40)
            y = self.rng.uniform(ARENA_Y0 + 40, ARENA_Y1 - 40)
            if dist2(x, y, p.x, p.y) > min_dist * min_dist:
                return x, y
        # repli : coin le plus éloigné
        corners = [(ARENA_X0 + 60, ARENA_Y0 + 60), (ARENA_X1 - 60, ARENA_Y0 + 60),
                   (ARENA_X0 + 60, ARENA_Y1 - 60), (ARENA_X1 - 60, ARENA_Y1 - 60)]
        return max(corners, key=lambda c: dist2(c[0], c[1], p.x, p.y))

    def queue_spawn(self, kind):
        if kind == "boss":
            x = ARENA_CX
            y = ARENA_Y0 + 150 if self.player.y > ARENA_CY else ARENA_Y1 - 150
            self.pending.append(dict(kind=kind, x=x, y=y, t=1.8, max=1.8))
        else:
            x, y = self.spawn_point()
            self.pending.append(dict(kind=kind, x=x, y=y, t=0.9, max=0.9))

    def spawn_enemy(self, kind, x, y, level=None):
        lvl = level if level is not None else max(1, self.wave // 5)
        e = Enemy(kind, x, y, self.hp_mult, self.speed_mult, lvl)
        self.enemies.append(e)
        if kind == "boss":
            self.boss = e
            self.shake = max(self.shake, 18)
            self.emit("boss_spawn")
        return e

    def update_waves(self, dt):
        if self.wave_state == "intro":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.wave_state = "fight"
        elif self.wave_state == "fight":
            self.spawn_timer -= dt
            alive = len(self.enemies) + len(self.pending)
            if self.wave_queue and self.spawn_timer <= 0 and alive < 60:
                group = 1 if self.rng.random() < 0.6 else self.rng.randint(2, 3)
                for _ in range(min(group, len(self.wave_queue))):
                    self.queue_spawn(self.wave_queue.pop(0))
                self.spawn_timer = max(0.22, 0.95 - 0.045 * self.wave) * group
            if not self.wave_queue and not self.pending and not self.enemies:
                self.wave_state = "clear"
                self.state_timer = 1.5
                self.set_banner("VAGUE %d NETTOYÉE" % self.wave, "Système stable — choisis un patch", 1.5, C_BIT)
                self.emit("wave_clear")
        elif self.wave_state == "clear":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.wave_state = "upgrade"
                self.upgrade_ready = True

        for s in self.pending[:]:
            s["t"] -= dt
            if s["t"] <= 0:
                self.pending.remove(s)
                self.spawn_enemy(s["kind"], s["x"], s["y"])
                self.burst(s["x"], s["y"], ENEMY_TYPES[s["kind"]]["color"], 10, 160)

    # ------------------------------------------------------------ améliorations
    def available_upgrades(self):
        p = self.player
        return [k for k, u in UPGRADES.items() if p.levels.get(k, 0) < u["max"]]

    def roll_upgrades(self, n=3):
        avail = self.available_upgrades()
        self.rng.shuffle(avail)
        return avail[:n]

    def apply_upgrade(self, key):
        p = self.player
        if key not in UPGRADES:
            raise KeyError(key)
        lvl = p.levels.get(key, 0)
        if lvl >= UPGRADES[key]["max"]:
            return False
        p.levels[key] = lvl + 1
        if key == "cadence":
            p.fire_rate *= 1.22
        elif key == "degats":
            p.damage *= 1.30
        elif key == "multitir":
            p.multishot += 1
        elif key == "perforation":
            p.pierce += 1
        elif key == "vitesse":
            p.speed_mult *= 1.12
        elif key == "integrite":
            p.max_hp += 1
            p.hp = p.max_hp
        elif key == "dash":
            p.dash_cd_max *= 0.78
        elif key == "bouclier":
            p.shield_max += 1
            p.shield = p.shield_max
            p.shield_regen = max(4.0, p.shield_regen - 1.5)
        elif key == "ricochet":
            p.bounce += 1
        elif key == "drone":
            p.drones += 1
        elif key == "critique":
            p.crit += 0.10
        elif key == "aimant":
            p.magnet *= 1.6
        elif key == "purge":
            p.purge_rate *= 1.35
        self.emit("upgrade")
        return True

    def choose_upgrade(self, key):
        self.apply_upgrade(key)
        self.start_wave(self.wave + 1)

    # ------------------------------------------------------------ effets
    def burst(self, x, y, color, n, speed, life=0.6, size=3):
        rng = self.rng
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            s = rng.uniform(0.25, 1.0) * speed
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s,
                                   rng.uniform(0.5, 1.0) * life, life, color, rng.uniform(1.5, size)])
        if len(self.particles) > 1100:
            del self.particles[:len(self.particles) - 1100]

    def popup(self, x, y, text, color=(255, 255, 255), size=0):
        self.texts.append(dict(x=x, y=y, text=text, t=0.9, max=0.9, color=color, size=size))
        if len(self.texts) > 40:
            del self.texts[0]

    def ring(self, x, y, color, max_r, life=0.45, width=3):
        self.rings.append(dict(x=x, y=y, color=color, r=4.0, max_r=max_r, t=life, max=life, w=width))

    # ------------------------------------------------------------ joueur
    def fire(self):
        p = self.player
        n = p.multishot
        spread = 0.12
        for i in range(n):
            a = p.angle + (i - (n - 1) / 2) * spread
            crit = self.rng.random() < p.crit
            self.pbullets.append(dict(
                x=p.x + math.cos(a) * 16, y=p.y + math.sin(a) * 16,
                vx=math.cos(a) * p.bullet_speed, vy=math.sin(a) * p.bullet_speed,
                dmg=p.damage * (2.5 if crit else 1.0), crit=crit,
                pierce=p.pierce, bounce=p.bounce, hit=set(), life=1.3))
        self.shots += n
        self.emit("shoot")

    def try_dash(self, inp):
        p = self.player
        if p.dash_cd > 0 or p.dashing or self.dead:
            return False
        mx, my = inp.move
        m = math.hypot(mx, my)
        if m < 0.1:
            mx, my = math.cos(p.angle), math.sin(p.angle)
            m = 1.0
        p.dash_dx, p.dash_dy = mx / m, my / m
        p.dash_time = 0.17
        p.dash_cd = p.dash_cd_max
        self.ring(p.x, p.y, C_PLAYER, 46, 0.25, 2)
        self.emit("dash")
        return True

    def try_purge(self):
        p = self.player
        if self.purge_charge < 1.0 or self.dead:
            return False
        self.purge_charge = 0.0
        self.purges += 1
        radius = 380
        for e in list(self.enemies):
            if dist2(e.x, e.y, p.x, p.y) < (radius + e.r) ** 2:
                self.damage_enemy(e, 40 if e.kind == "boss" else 12 * self.hp_mult, False)
        self.purge_charge = 0.0  # les éliminations de la purge ne la rechargent pas
        for b in self.ebullets:
            self.burst(b["x"], b["y"], C_EBULLET, 2, 80, 0.3)
        self.ebullets.clear()
        self.ring(p.x, p.y, (255, 255, 255), radius, 0.6, 6)
        self.ring(p.x, p.y, C_PLAYER, radius * 0.7, 0.5, 3)
        self.shake = max(self.shake, 22)
        self.emit("purge")
        return True

    def hurt(self):
        p = self.player
        if p.invulnerable or self.dead:
            return False
        if p.shield > 0:
            p.shield -= 1
            p.shield_timer = p.shield_regen
            p.invuln = 0.6
            self.ring(p.x, p.y, (80, 160, 255), 60, 0.35, 4)
            self.emit("shield")
            return True
        p.hp -= 1
        self.damage_taken += 1
        p.invuln = 1.1
        if self.combo >= 8:
            self.popup(p.x, p.y - 30, "COMBO PERDU", (255, 90, 90))
        self.combo = 0
        self.combo_timer = 0
        self.shake = max(self.shake, 15)
        self.hurt_flash = 0.35
        self.burst(p.x, p.y, (255, 80, 80), 26, 300)
        # repousse les virus proches
        for e in self.enemies:
            if e.kind != "boss" and dist2(e.x, e.y, p.x, p.y) < 140 * 140:
                d = math.hypot(e.x - p.x, e.y - p.y) or 1
                e.vx += (e.x - p.x) / d * 420
                e.vy += (e.y - p.y) / d * 420
        self.emit("hurt")
        if p.hp <= 0:
            self.dead = True
            self.dead_timer = 1.6
            self.burst(p.x, p.y, C_PLAYER, 90, 520, 1.2, 4)
            self.ring(p.x, p.y, C_PLAYER, 260, 0.9, 5)
            self.shake = 30
            self.emit("gameover")
        return True

    def update_player(self, dt, inp):
        p = self.player
        if self.dead:
            return
        ax, ay = inp.aim
        p.angle = math.atan2(ay - p.y, ax - p.x) if (ax, ay) != (p.x, p.y) else p.angle
        p.invuln = max(0.0, p.invuln - dt)
        p.dash_cd = max(0.0, p.dash_cd - dt)
        if p.shield < p.shield_max:
            p.shield_timer -= dt
            if p.shield_timer <= 0:
                p.shield += 1
                p.shield_timer = p.shield_regen
                self.emit("shield_up")
        if inp.dash:
            self.try_dash(inp)
        if inp.purge:
            self.try_purge()
        mx, my = inp.move
        m = math.hypot(mx, my)
        if m > 1:
            mx, my = mx / m, my / m
        if p.dashing:
            p.dash_time -= dt
            vx, vy = p.dash_dx * p.speed * 3.4, p.dash_dy * p.speed * 3.4
            if self.rng.random() < 0.9:
                self.particles.append([p.x, p.y, -vx * 0.05, -vy * 0.05, 0.3, 0.3, C_PLAYER, 3.5])
        else:
            # légère inertie pour un ressenti fluide
            k = min(1.0, dt * 18)
            vx = p.vx + (mx * p.speed - p.vx) * k
            vy = p.vy + (my * p.speed - p.vy) * k
        p.vx, p.vy = vx, vy
        p.x = clamp(p.x + vx * dt, ARENA_X0 + p.r, ARENA_X1 - p.r)
        p.y = clamp(p.y + vy * dt, ARENA_Y0 + p.r, ARENA_Y1 - p.r)
        p.fire_cd -= dt
        if inp.firing and p.fire_cd <= 0:
            self.fire()
            p.fire_cd = max(p.fire_cd, -0.05) + 1.0 / p.fire_rate
        if p.fire_cd < 0 and not inp.firing:
            p.fire_cd = 0
        # drones
        if p.drones:
            self.drone_angle += dt * 3.0
            for (dx, dy) in self.drone_positions():
                for e in self.enemies:
                    if e.drone_cd <= 0 and dist2(dx, dy, e.x, e.y) < (12 + e.r) ** 2:
                        e.drone_cd = 0.25
                        self.damage_enemy(e, 1.5 * p.damage, False)
                for b in self.ebullets[:]:
                    if dist2(dx, dy, b["x"], b["y"]) < (12 + b["r"]) ** 2:
                        self.ebullets.remove(b)
                        self.burst(b["x"], b["y"], C_EBULLET, 4, 90, 0.3)

    def drone_positions(self):
        p = self.player
        out = []
        for i in range(p.drones):
            a = self.drone_angle + i * math.tau / p.drones
            out.append((p.x + math.cos(a) * 62, p.y + math.sin(a) * 62))
        return out

    # ------------------------------------------------------------ virus
    def damage_enemy(self, e, dmg, crit):
        if e.dead:
            return
        e.hp -= dmg
        e.flash = 0.08
        if crit:
            self.popup(e.x, e.y - e.r - 8, "CRIT", (255, 230, 80))
        if e.hp <= 0:
            self.kill_enemy(e)
        else:
            self.emit("hit")

    def kill_enemy(self, e):
        e.dead = True
        self.kills += 1
        self.combo += 1
        self.combo_timer = COMBO_WINDOW
        self.max_combo = max(self.max_combo, self.combo)
        mult = self.multiplier
        pts = e.score * mult
        self.score += pts
        big = e.kind in ("trojan", "boss")
        self.popup(e.x, e.y, "+%d" % pts if mult == 1 else "+%d ×%d" % (pts, mult),
                   (255, 255, 255) if mult == 1 else (255, 220, 90), 1 if big else 0)
        self.burst(e.x, e.y, e.color, 18 + e.r, 120 + e.r * 9, 0.7, 4)
        self.burst(e.x, e.y, (255, 255, 255), 6, 200, 0.3, 2)
        self.ring(e.x, e.y, e.color, e.r * 3.2, 0.4, 3)
        self.shake = max(self.shake, 4 + e.r * 0.25)
        self.purge_charge = min(1.0, self.purge_charge + (0.5 if e.kind == "boss" else 0.03) * self.player.purge_rate)
        self.emit("explode_big" if big else "explode")
        if mult > 1 and self.combo % 8 == 0:
            self.emit("combo")
        # butin
        nbits = 6 if e.kind == "boss" else (1 if e.r < 12 else 2 if e.r < 18 else 3)
        for _ in range(nbits):
            a = self.rng.uniform(0, math.tau)
            s = self.rng.uniform(60, 180)
            self.pickups.append(dict(kind="bit", x=e.x, y=e.y, vx=math.cos(a) * s, vy=math.sin(a) * s, t=12.0))
        heal_chance = 1.0 if e.kind == "boss" else (0.06 if e.kind == "trojan" else 0.025)
        if self.rng.random() < heal_chance:
            self.pickups.append(dict(kind="patch", x=e.x, y=e.y, vx=0.0, vy=0.0, t=14.0))
        # comportements spéciaux
        if e.kind == "forkbomb":
            for i in range(2):
                a = self.rng.uniform(0, math.tau)
                m = self.spawn_enemy("fork_mini", e.x + math.cos(a) * 10, e.y + math.sin(a) * 10)
                m.vx, m.vy = math.cos(a) * 260, math.sin(a) * 260
                m.spawn_anim = 0
        elif e.kind == "trojan":
            for i in range(3):
                a = i * math.tau / 3 + self.rng.uniform(0, 1)
                w = self.spawn_enemy("ver", e.x + math.cos(a) * 14, e.y + math.sin(a) * 14)
                w.maxhp = w.hp = 1.0 * self.hp_mult
                w.vx, w.vy = math.cos(a) * 240, math.sin(a) * 240
                w.spawn_anim = 0
        elif e.kind == "boss":
            self.bosses_killed += 1
            self.boss = None
            self.burst(e.x, e.y, (255, 255, 255), 80, 700, 1.4, 5)
            self.ring(e.x, e.y, C_BOSS, 520, 1.0, 8)
            self.shake = 34
            for b in self.ebullets:
                self.burst(b["x"], b["y"], C_EBULLET, 2, 60, 0.3)
            self.ebullets.clear()
            self.set_banner("%s ÉLIMINÉ" % e.name, "+%d points" % pts, 2.0, (255, 230, 80))
            self.emit("boss_down")

    def enemy_shoot(self, e, angle, speed=260, r=6):
        self.ebullets.append(dict(x=e.x + math.cos(angle) * e.r, y=e.y + math.sin(angle) * e.r,
                                  vx=math.cos(angle) * speed, vy=math.sin(angle) * speed, r=r, life=6.0))

    def update_enemy(self, e, dt):
        p = self.player
        dx = p.x - e.x
        dy = p.y - e.y
        d = math.hypot(dx, dy) or 1e-6
        ux, uy = dx / d, dy / d
        k = e.kind
        e.flash = max(0.0, e.flash - dt)
        e.drone_cd = max(0.0, e.drone_cd - dt)
        if e.spawn_anim > 0:
            e.spawn_anim -= dt
        tvx = tvy = 0.0
        steer = 5.0
        if self.dead:
            tvx, tvy = -ux * e.speed * 0.3, -uy * e.speed * 0.3
        elif k in ("ver", "fork_mini"):
            wob = math.sin(self.time * 5 + e.seed) * 0.6
            c, s = math.cos(wob), math.sin(wob)
            tvx, tvy = (ux * c - uy * s) * e.speed, (ux * s + uy * c) * e.speed
        elif k in ("trojan", "forkbomb"):
            tvx, tvy = ux * e.speed, uy * e.speed
        elif k == "spyware":
            if d > 330:
                f = 1.0
            elif d < 230:
                f = -1.0
            else:
                f = 0.0
            side = 1 if math.sin(self.time * 0.7 + e.seed) > 0 else -1
            tvx = ux * e.speed * f - uy * e.speed * 0.6 * side
            tvy = uy * e.speed * f + ux * e.speed * 0.6 * side
            e.timer -= dt
            if e.timer <= 0 and d < 650:
                self.enemy_shoot(e, math.atan2(dy, dx), 250 + 6 * self.wave)
                e.timer = max(1.0, 2.0 - 0.04 * self.wave) + self.rng.uniform(0, 0.6)
                self.emit("enemy_shoot")
        elif k == "ransomware":
            if e.state == "chase":
                tvx, tvy = ux * e.speed, uy * e.speed
                e.timer -= dt
                if e.timer <= 0 and d < 380:
                    e.state = "aim"
                    e.timer = 0.65
            elif e.state == "aim":
                steer = 10
                e.charge_dx, e.charge_dy = ux, uy
                e.timer -= dt
                if e.timer <= 0:
                    e.state = "charge"
                    e.timer = 0.55
                    self.emit("charge")
            elif e.state == "charge":
                steer = 30
                tvx, tvy = e.charge_dx * 640, e.charge_dy * 640
                e.timer -= dt
                if e.timer <= 0:
                    e.state = "recover"
                    e.timer = 0.7
            else:
                e.timer -= dt
                if e.timer <= 0:
                    e.state = "chase"
                    e.timer = self.rng.uniform(1.0, 2.2)
        elif k == "boss":
            tvx, tvy, steer = self.update_boss(e, dt, ux, uy, d)
        kk = min(1.0, dt * steer)
        e.vx += (tvx - e.vx) * kk
        e.vy += (tvy - e.vy) * kk
        e.x = clamp(e.x + e.vx * dt, ARENA_X0 + e.r, ARENA_X1 - e.r)
        e.y = clamp(e.y + e.vy * dt, ARENA_Y0 + e.r, ARENA_Y1 - e.r)
        e.angle += dt * (2.0 if k != "boss" else 0.6)

    def update_boss(self, e, dt, ux, uy, d):
        rage = 1.4 if e.hp < e.maxhp * 0.5 else 1.0
        lvl = e.level
        e.timer -= dt * rage
        tvx, tvy, steer = ux * e.speed * 0.7, uy * e.speed * 0.7, 3.0
        bs = 200 * (1 + 0.1 * (lvl - 1))
        if e.state == "idle":
            if e.timer <= 0:
                patterns = ["ring", "spiral", "summon", "charge_aim"]
                e.state = patterns[e.cycle % len(patterns)]
                e.cycle += 1
                if e.state == "ring":
                    e.count = 3 + (1 if rage > 1 else 0)
                    e.sub = 0.2
                elif e.state == "spiral":
                    e.timer = 2.6
                    e.sub = 0
                elif e.state == "charge_aim":
                    e.timer = 0.8
                    self.emit("charge")
        elif e.state == "ring":
            tvx, tvy = tvx * 0.4, tvy * 0.4
            e.sub -= dt * rage
            if e.sub <= 0:
                n = 16 + 4 * lvl
                off = e.spin
                e.spin += math.pi / n
                for i in range(n):
                    self.enemy_shoot(e, off + i * math.tau / n, bs, 7)
                self.emit("boss_shoot")
                e.count -= 1
                e.sub = 0.75
                if e.count <= 0:
                    e.state = "idle"
                    e.timer = 1.3
        elif e.state == "spiral":
            tvx = tvy = 0.0
            e.sub -= dt * rage
            if e.sub <= 0:
                arms = 2 + lvl
                for i in range(arms):
                    self.enemy_shoot(e, e.spin + i * math.tau / arms, bs * 0.9, 6)
                e.spin += 0.21
                e.sub = 0.075
                if self.rng.random() < 0.3:
                    self.emit("enemy_shoot")
            if e.timer <= 0:
                e.state = "idle"
                e.timer = 1.2
        elif e.state == "summon":
            n = 3 + lvl
            for i in range(n):
                a = i * math.tau / n
                w = self.spawn_enemy("ver", e.x + math.cos(a) * (e.r + 20), e.y + math.sin(a) * (e.r + 20))
                w.vx, w.vy = math.cos(a) * 300, math.sin(a) * 300
            self.ring(e.x, e.y, C_WORM, 150, 0.5, 4)
            self.emit("summon")
            e.state = "idle"
            e.timer = 1.4
        elif e.state == "charge_aim":
            tvx = tvy = 0.0
            steer = 8
            e.charge_dx, e.charge_dy = ux, uy
            if e.timer <= 0:
                e.state = "charge"
                e.timer = 0.75
                self.shake = max(self.shake, 8)
        elif e.state == "charge":
            tvx, tvy, steer = e.charge_dx * 560, e.charge_dy * 560, 20
            if e.timer <= 0:
                e.state = "idle"
                e.timer = 1.3
        return tvx, tvy, steer

    def separate(self):
        es = [e for e in self.enemies if e.kind != "boss"]
        n = len(es)
        for i in range(n):
            a = es[i]
            for j in range(i + 1, n):
                b = es[j]
                dx = b.x - a.x
                dy = b.y - a.y
                rr = a.r + b.r
                d2 = dx * dx + dy * dy
                if 0 < d2 < rr * rr:
                    d = math.sqrt(d2)
                    push = (rr - d) * 0.5 / d
                    a.x -= dx * push
                    a.y -= dy * push
                    b.x += dx * push
                    b.y += dy * push

    # ------------------------------------------------------------ boucle
    def update(self, dt, inp=None):
        if inp is None:
            inp = Input()
        dt = min(dt, 1 / 30)
        if self.wave_state == "upgrade":
            return
        self.time += dt
        p = self.player
        self.shake *= math.exp(-dt * 9)
        if self.shake < 0.2:
            self.shake = 0
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        if self.banner:
            self.banner["t"] -= dt
            if self.banner["t"] <= 0:
                self.banner = None
        if self.combo_timer > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.combo = 0

        self.update_player(dt, inp)
        if not self.dead:
            self.update_waves(dt)

        for e in self.enemies:
            self.update_enemy(e, dt)
        self.separate()

        # projectiles du joueur
        for b in self.pbullets:
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            b["life"] -= dt
            out_x = b["x"] < ARENA_X0 or b["x"] > ARENA_X1
            out_y = b["y"] < ARENA_Y0 or b["y"] > ARENA_Y1
            if out_x or out_y:
                if b["bounce"] > 0:
                    b["bounce"] -= 1
                    if out_x:
                        b["vx"] = -b["vx"]
                    if out_y:
                        b["vy"] = -b["vy"]
                    b["x"] = clamp(b["x"], ARENA_X0, ARENA_X1)
                    b["y"] = clamp(b["y"], ARENA_Y0, ARENA_Y1)
                    b["hit"].clear()
                else:
                    b["life"] = 0
                    self.burst(clamp(b["x"], ARENA_X0, ARENA_X1), clamp(b["y"], ARENA_Y0, ARENA_Y1),
                               (120, 220, 255), 3, 90, 0.25, 2)
                    continue
            for e in self.enemies:
                if e.dead or e.id in b["hit"]:
                    continue
                rr = e.r + 5
                if dist2(b["x"], b["y"], e.x, e.y) < rr * rr:
                    b["hit"].add(e.id)
                    self.hits += 1
                    self.damage_enemy(e, b["dmg"], b["crit"])
                    self.burst(b["x"], b["y"], e.color, 4, 140, 0.25, 2)
                    if b["pierce"] > 0:
                        b["pierce"] -= 1
                    else:
                        b["life"] = 0
                        break
        self.pbullets = [b for b in self.pbullets if b["life"] > 0]

        # projectiles ennemis
        for b in self.ebullets:
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            b["life"] -= dt
            if not (ARENA_X0 - 10 < b["x"] < ARENA_X1 + 10 and ARENA_Y0 - 10 < b["y"] < ARENA_Y1 + 10):
                b["life"] = 0
                continue
            if not self.dead and dist2(b["x"], b["y"], p.x, p.y) < (b["r"] + p.r - 4) ** 2:
                if not p.invulnerable:
                    b["life"] = 0
                    self.hurt()
        self.ebullets = [b for b in self.ebullets if b["life"] > 0]

        # contact virus / joueur
        if not self.dead and not p.invulnerable:
            for e in self.enemies:
                if not e.dead and e.spawn_anim <= 0.1 and dist2(e.x, e.y, p.x, p.y) < (e.r + p.r - 3) ** 2:
                    self.hurt()
                    break
        self.enemies = [e for e in self.enemies if not e.dead]

        # butin
        collect_all = self.wave_state == "clear"
        for it in self.pickups:
            it["t"] -= dt
            d = math.hypot(p.x - it["x"], p.y - it["y"]) or 1e-6
            if not self.dead and (d < p.magnet or collect_all):
                pull = 900 if collect_all else 520
                it["vx"] += (p.x - it["x"]) / d * pull * dt * 4
                it["vy"] += (p.y - it["y"]) / d * pull * dt * 4
                sp = math.hypot(it["vx"], it["vy"])
                if sp > pull:
                    it["vx"] *= pull / sp
                    it["vy"] *= pull / sp
            else:
                it["vx"] *= math.exp(-dt * 4)
                it["vy"] *= math.exp(-dt * 4)
            it["x"] = clamp(it["x"] + it["vx"] * dt, ARENA_X0 + 6, ARENA_X1 - 6)
            it["y"] = clamp(it["y"] + it["vy"] * dt, ARENA_Y0 + 6, ARENA_Y1 - 6)
            if not self.dead and d < p.r + 10:
                it["t"] = 0
                if it["kind"] == "bit":
                    self.score += 5 * self.multiplier
                    self.purge_charge = min(1.0, self.purge_charge + 0.008 * p.purge_rate)
                    self.emit("pickup")
                else:
                    if p.hp < p.max_hp:
                        p.hp += 1
                        self.popup(p.x, p.y - 26, "+1 INTÉGRITÉ", C_BIT)
                    else:
                        self.score += 250
                        self.popup(p.x, p.y - 26, "+250", C_BIT)
                    self.emit("heal")
        self.pickups = [it for it in self.pickups if it["t"] > 0]

        # particules, textes, anneaux
        f = math.exp(-dt * 3.5)
        for q in self.particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[2] *= f
            q[3] *= f
            q[4] -= dt
        self.particles = [q for q in self.particles if q[4] > 0]
        for t in self.texts:
            t["t"] -= dt
            t["y"] -= 40 * dt
        self.texts = [t for t in self.texts if t["t"] > 0]
        for r in self.rings:
            r["t"] -= dt
            r["r"] = r["max_r"] * (1 - (r["t"] / r["max"]) ** 2)
        self.rings = [r for r in self.rings if r["t"] > 0]

        if self.dead:
            self.dead_timer -= dt
            if self.dead_timer <= 0:
                self.game_over = True
