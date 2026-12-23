"""Suite de tests de Noyau Néon (logique, contrôles, scores, audio, lancement)."""
import json
import math
import os
import subprocess
import sys

import pygame
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from noyau_neon import controls  # noqa: E402
from noyau_neon import world as wmod  # noqa: E402
from noyau_neon.world import World, Input, Enemy, UPGRADES, combo_multiplier  # noqa: E402
from noyau_neon.scores import ScoreBoard, Settings  # noqa: E402


def quiet_world(**kw):
    w = World(seed=1, **kw)
    w.wave_queue.clear()
    w.wave_state = "fight"
    w.pending.clear()
    return w


# ------------------------------------------------------------------ contrôles
@pytest.mark.parametrize("keys,expected", [
    ({pygame.K_z}, (0, -1)), ({pygame.K_q}, (-1, 0)), ({pygame.K_s}, (0, 1)), ({pygame.K_d}, (1, 0)),   # AZERTY
    ({pygame.K_w}, (0, -1)), ({pygame.K_a}, (-1, 0)),                                                  # QWERTY
    ({pygame.K_UP}, (0, -1)), ({pygame.K_LEFT}, (-1, 0)), ({pygame.K_DOWN}, (0, 1)), ({pygame.K_RIGHT}, (1, 0)),
])
def test_deplacements_azerty_qwerty_fleches(keys, expected):
    assert controls.move_vector(keys) == (float(expected[0]), float(expected[1]))


def test_diagonale_normalisee():
    dx, dy = controls.move_vector({pygame.K_z, pygame.K_d})
    assert math.isclose(math.hypot(dx, dy), 1.0, rel_tol=1e-3)
    assert dx > 0 and dy < 0


def test_touches_opposees_s_annulent():
    assert controls.move_vector({pygame.K_q, pygame.K_d}) == (0.0, 0.0)


def test_scancodes_position_physique():
    # Disposition exotique : seul le scancode (position physique) est connu
    assert controls.move_vector(set(), {pygame.KSCAN_W}) == (0.0, -1.0)
    assert controls.move_vector(set(), {pygame.KSCAN_A}) == (-1.0, 0.0)


def test_chiffres_azerty_sans_maj():
    # Sur AZERTY, la touche 1/2/3 sans Maj envoie & / é / "
    assert controls.digit_index(pygame.K_AMPERSAND, 0) == 0
    assert controls.digit_index(0xE9, 0) == 1
    assert controls.digit_index(pygame.K_QUOTEDBL, 0) == 2
    assert controls.digit_index(0, pygame.KSCAN_2) == 1
    assert controls.digit_index(pygame.K_3, 0) == 2
    assert controls.digit_index(pygame.K_x, 0) is None


def test_etiquettes_disposition():
    assert controls.move_label("AZERTY") == "ZQSD"
    assert controls.move_label("QWERTY") == "WASD"
    assert controls.other_layout("AZERTY") == "QWERTY"
    assert controls.other_layout("QWERTY") == "AZERTY"


def test_devine_disposition(monkeypatch):
    for v in ("LC_ALL", "LC_CTYPE", "LANG"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    assert controls.guess_layout() == "AZERTY"
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert controls.guess_layout() == "QWERTY"


# ------------------------------------------------------------------ joueur
def test_deplacement_joueur_et_limites_arene():
    w = quiet_world()
    p = w.player
    x0 = p.x
    for _ in range(30):
        w.update(1 / 60, Input(move=(1, 0)))
    assert p.x > x0
    for _ in range(600):
        w.update(1 / 60, Input(move=(1, 0)))
    assert p.x <= wmod.ARENA_X1 - p.r + 1e-6


def test_tir_et_cadence():
    w = quiet_world()
    for _ in range(60):  # 1 seconde
        w.update(1 / 60, Input(aim=(w.player.x, 0), firing=True))
    assert 5 <= w.shots <= 8
    assert all(b["vy"] < 0 for b in w.pbullets)


def test_collision_projectile_detruit_virus():
    w = quiet_world()
    p = w.player
    e = w.spawn_enemy("ver", p.x, p.y - 150)
    e.spawn_anim = 0
    e.speed = 0
    for _ in range(90):
        w.update(1 / 60, Input(aim=(e.x, e.y), firing=True))
    assert e.dead and w.kills >= 1 and w.score > 0 and w.hits >= 1


def test_contact_virus_blesse_le_joueur():
    w = quiet_world()
    p = w.player
    e = w.spawn_enemy("trojan", p.x + 5, p.y)
    e.spawn_anim = 0
    w.update(1 / 60, Input())
    assert p.hp == p.max_hp - 1
    assert p.invuln > 0
    hp = p.hp
    w.update(1 / 60, Input())  # invulnérabilité temporaire
    assert p.hp == hp


def test_dash_rend_invincible_et_recharge():
    w = quiet_world()
    p = w.player
    w.update(1 / 60, Input(move=(1, 0), dash=True))
    assert p.dashing and p.invulnerable
    assert p.dash_cd > 0
    assert "dash" in w.pop_events()
    e = w.spawn_enemy("trojan", p.x, p.y)
    e.spawn_anim = 0
    w.update(1 / 60, Input(move=(1, 0)))
    assert p.hp == p.max_hp  # aucun dégât pendant le dash
    assert not w.try_dash(Input(move=(1, 0)))  # en recharge


def test_bouclier_absorbe_un_coup():
    w = quiet_world()
    w.apply_upgrade("bouclier")
    p = w.player
    assert p.shield == 1
    w.hurt()
    assert p.hp == p.max_hp and p.shield == 0


def test_mort_et_game_over():
    w = quiet_world()
    w.player.hp = 1
    w.hurt()
    assert w.dead
    for _ in range(200):
        w.update(1 / 60, Input())
    assert w.game_over


# ------------------------------------------------------------------ combos / purge
def test_multiplicateur_de_combo():
    assert combo_multiplier(0) == 1
    assert combo_multiplier(8) == 2
    assert combo_multiplier(200) == 8


def test_combo_augmente_le_score_et_se_reinitialise():
    w = quiet_world()
    for i in range(10):
        e = w.spawn_enemy("ver", 200 + i * 30, 200)
        w.kill_enemy(e)
    assert w.combo == 10 and w.multiplier == 2
    w.hurt()
    assert w.combo == 0


def test_purge_vide_les_tirs_et_endommage():
    w = quiet_world()
    p = w.player
    e = w.spawn_enemy("trojan", p.x + 100, p.y)
    w.ebullets.append(dict(x=p.x + 50, y=p.y, vx=0, vy=0, r=6, life=5))
    assert not w.try_purge()  # jauge vide
    w.purge_charge = 1.0
    assert w.try_purge()
    assert not w.ebullets and e.hp < e.maxhp and w.purge_charge == 0


def test_fork_bomb_se_divise_et_cheval_de_troie_libere_des_vers():
    w = quiet_world()
    f = w.spawn_enemy("forkbomb", 300, 300)
    w.kill_enemy(f)
    assert sum(1 for e in w.enemies if e.kind == "fork_mini") == 2
    t = w.spawn_enemy("trojan", 500, 300)
    w.kill_enemy(t)
    assert sum(1 for e in w.enemies if e.kind == "ver" and not e.dead) == 3


def test_spyware_tire():
    w = quiet_world()
    s = w.spawn_enemy("spyware", w.player.x + 300, w.player.y)
    s.timer = 0
    w.update(1 / 60, Input())
    assert len(w.ebullets) == 1


# ------------------------------------------------------------------ vagues / boss
def test_progression_des_vagues():
    w = World(seed=3)
    assert w.wave == 1 and len(w.wave_queue) > 0
    inp = Input()
    for _ in range(60 * 60):
        for e in w.enemies:
            e.hp = 0
            w.kill_enemy(e)
        w.player.invuln = 1.0
        w.update(1 / 60, inp)
        if w.upgrade_ready:
            break
    assert w.upgrade_ready and w.wave_state == "upgrade"
    choices = w.roll_upgrades(3)
    assert len(choices) == 3 and len(set(choices)) == 3
    w.choose_upgrade(choices[0])
    assert w.wave == 2 and not w.upgrade_ready


def test_nouveaux_virus_debloques():
    w = World(seed=1)
    assert [k for k, _ in w.unlocked(1)] == ["ver"]
    kinds = [k for k, _ in w.unlocked(6)]
    assert {"forkbomb", "trojan", "spyware", "ransomware"} <= set(kinds)


def test_vague_de_boss():
    w = World(seed=1, start_wave=5)
    assert w.is_boss_wave(5) and w.wave_queue[0] == "boss"
    assert "boss_alert" in w.pop_events()
    for _ in range(60 * 5):
        w.player.invuln = 1.0
        w.update(1 / 60, Input())
        if w.boss:
            break
    b = w.boss
    assert b is not None and b.name == "ROOTKIT" and b.maxhp > 100
    # le boss attaque (salves / spirale / invocation)
    for _ in range(60 * 12):
        w.player.invuln = 1.0
        w.update(1 / 60, Input())
    assert b.cycle >= 2
    w.kill_enemy(b)
    assert w.bosses_killed == 1 and w.boss is None and "boss_down" in w.pop_events()


def test_ameliorations_appliquees_et_plafonnees():
    w = quiet_world()
    p = w.player
    rate = p.fire_rate
    assert w.apply_upgrade("cadence") and p.fire_rate > rate
    w.apply_upgrade("multitir")
    assert p.multishot == 2
    w.apply_upgrade("integrite")
    assert p.max_hp == 6 and p.hp == 6
    for _ in range(10):
        w.apply_upgrade("ricochet")
    assert p.levels["ricochet"] == UPGRADES["ricochet"]["max"]
    assert "ricochet" not in w.available_upgrades()
    with pytest.raises(KeyError):
        w.apply_upgrade("inexistant")


def test_multitir_tire_plusieurs_projectiles():
    w = quiet_world()
    w.apply_upgrade("multitir")
    w.apply_upgrade("multitir")
    w.fire()
    assert len(w.pbullets) == 3


def test_ricochet_rebondit():
    w = quiet_world()
    w.apply_upgrade("ricochet")
    w.pbullets.append(dict(x=wmod.ARENA_X1 - 2, y=300, vx=800, vy=0, dmg=1, crit=False, pierce=0, bounce=1, hit=set(), life=1))
    w.update(1 / 60, Input())
    assert w.pbullets and w.pbullets[0]["vx"] < 0


def test_drone_endommage_les_virus():
    w = quiet_world()
    w.apply_upgrade("drone")
    (dx, dy), = w.drone_positions()
    e = w.spawn_enemy("trojan", dx, dy)
    e.speed = 0
    hp = e.hp
    w.update(1 / 60, Input())
    assert e.hp < hp


# ------------------------------------------------------------------ scores
def test_scores_sauvegarde_et_lecture(tmp_path):
    path = tmp_path / "noyau-neon" / "scores.json"
    b = ScoreBoard(path)
    assert b.entries == [] and b.qualifies(10)
    assert b.add("Étienne", 5000, 7, 120, 300.5) == 1
    assert b.add("Bob", 9000, 9, 200, 400) == 1
    assert b.add("Zoé", 100, 1, 3, 10) == 3
    b2 = ScoreBoard(path)
    assert [e["nom"] for e in b2.entries] == ["Bob", "Étienne", "Zoé"]
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["scores"][1]["nom"] == "Étienne"


def test_scores_top10(tmp_path):
    b = ScoreBoard(tmp_path / "s.json")
    for i in range(15):
        b.add("J%d" % i, (i + 1) * 100)
    assert len(b.entries) == 10 and b.entries[0]["score"] == 1500
    assert not b.qualifies(50) and b.qualifies(10000)


def test_scores_fichier_corrompu(tmp_path):
    p = tmp_path / "scores.json"
    p.write_text("{ceci n'est pas du json", encoding="utf-8")
    b = ScoreBoard(p)
    assert b.entries == [] and b.error
    assert b.add("A", 10) == 1  # réécrit proprement


def test_scores_dossier_non_inscriptible(tmp_path):
    ro = tmp_path / "ro"
    ro.mkdir()
    os.chmod(ro, 0o500)
    try:
        b = ScoreBoard(ro / "sub" / "scores.json")
        b.add("A", 10)  # ne doit pas lever d'exception
        assert b.entries and (b.error or os.geteuid() == 0)
    finally:
        os.chmod(ro, 0o700)


def test_chemin_xdg(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert ScoreBoard().path == tmp_path / "noyau-neon" / "scores.json"
    monkeypatch.delenv("XDG_DATA_HOME")
    assert str(ScoreBoard().path).endswith(".local/share/noyau-neon/scores.json")


def test_reglages(tmp_path):
    s = Settings(tmp_path / "settings.json")
    s["disposition"] = "QWERTY"
    assert s.save()
    assert Settings(tmp_path / "settings.json")["disposition"] == "QWERTY"


# ------------------------------------------------------------------ audio
def test_audio_sans_peripherique(monkeypatch):
    from noyau_neon import audio as amod

    def boom(*a, **k):
        raise pygame.error("No available audio device")
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", boom)
    a = amod.Audio()
    assert not a.ok and "audio" in a.reason
    assert a.play("shoot") is False
    a.start_music()
    a.toggle_music()
    a.duck(True)  # aucune exception


def test_audio_desactive():
    from noyau_neon import audio as amod
    a = amod.Audio(enabled=False)
    assert not a.ok and a.play("explode") is False


def test_synthese_des_sons():
    from noyau_neon import audio as amod
    sfx = amod.make_sfx()
    for name in ("shoot", "hit", "explode", "dash", "pickup", "upgrade", "boss_alert", "gameover", "hurt", "purge"):
        assert name in sfx and len(sfx[name]) > 100
        assert float(abs(sfx[name]).max()) <= 1.0
    m = amod.make_music()
    assert 15 < len(m) / amod.RATE < 20 and float(abs(m).max()) <= 0.56


# ------------------------------------------------------------------ lancement réel
def _run(args, extra_env=None, timeout=90):
    env = dict(os.environ)
    env.update({"SDL_VIDEODRIVER": "dummy", "PYGAME_HIDE_SUPPORT_PROMPT": "1"})
    env.update(extra_env or {})
    return subprocess.run([sys.executable, "-m", "noyau_neon"] + args, cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=timeout)


def test_lancement_sans_audio(tmp_path):
    r = _run(["--images", "90", "--dt-fixe"], {"SDL_AUDIODRIVER": "pilote_inexistant", "XDG_DATA_HOME": str(tmp_path)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "audio : muet" in r.stdout
    assert "Traceback" not in r.stderr


def test_lancement_demo_muet(tmp_path):
    r = _run(["--demo", "--muet", "--images", "900", "--dt-fixe", "--vague", "5"], {"XDG_DATA_HOME": str(tmp_path)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Nouvelle partie" in r.stdout
    assert "Traceback" not in r.stderr


def _renderer():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1280, 720))
    from noyau_neon.render import Renderer
    return Renderer()


def test_hud_purge_ne_recouvre_pas_la_vague():
    r = _renderer()
    for hp, shields in ((5, 0), (9, 3), (9, 0)):
        slots = r.hud_slots(hp, shields)
        vague_left = (1280 / 2 + 60) - r.f_hud.size("VAGUE 10")[0] / 2
        purge_right = slots["px0"] + r.f_tiny.size("PURGE [E]  PRÊTE !")[0]
        assert purge_right < vague_left - 4, (hp, shields, purge_right, vague_left)
        assert slots["dx0"] + slots["dash_w"] <= slots["px0"]


def test_hud_virus_restants_hors_ligne_infos():
    r = _renderer()
    info = "AZERTY · ZQSD  [Tab]     Musique ON [M]     Sons ON [N]     Tir auto OFF [F]"
    info_right = 24 + r.f_tiny.size(info)[0]
    rest = "virus restants : 16"
    rest_left = 1280 - 24 - r.f_tiny.size(rest)[0]
    assert info_right < rest_left - 8


def test_present_met_a_l_echelle_et_mappe_la_souris():
    r = _renderer()
    r.canvas.fill((12, 34, 56))
    screen = pygame.display.set_mode((900, 540))
    r.present(screen, shake=0, crt=False, hurt=0)
    scale, dx, dy = r.view
    assert scale < 1.0
    assert dx >= 0 and dy >= 0
    # le centre logique doit retomber au centre de la fenêtre
    lx, ly = r.to_logical((450, 270))
    assert abs(lx - 640) < 2 and abs(ly - 360) < 2
    # un pixel au centre de l'écran n'est plus un simple recadrage 900×540
    assert screen.get_size() == (900, 540)
    pygame.display.set_mode((1280, 720))


def test_play_sh_sans_display_message_francais():
    env = dict(os.environ)
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("SDL_VIDEODRIVER", None)
    r = subprocess.run(["bash", os.path.join(ROOT, "play.sh"), "--images", "10"],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=20)
    assert r.returncode == 1
    assert "Aucun affichage graphique détecté" in r.stderr
    assert "Première installation" not in r.stdout
    assert "Traceback" not in r.stderr


def test_nom_par_defaut_neutre():
    from noyau_neon.scores import Settings
    assert Settings.DEFAULTS["dernier_nom"] == "JOUEUR"
