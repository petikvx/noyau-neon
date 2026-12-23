# NOYAU NÉON

> `root@noyau:~# ./defense --purge-all`

**Noyau Néon** est un shooter arcade *roguelite* en vue de dessus (twin-stick) à l'esthétique
synthwave / CRT. Tu incarnes un **processus de défense** lâché dans le noyau d'un système
infecté : vers, fork bombs, chevaux de Troie, spywares et ransomwares déferlent par vagues,
et toutes les 5 vagues un **boss** (Rootkit, Botnet Hydra, Zero-Day, Ver de Morris…) tente de
prendre le contrôle. Survis, enchaîne les combos, installe des patchs entre les vagues et
inscris ton nom au tableau des meilleurs scores.

Jeu 100 % autonome : graphismes vectoriels néon dessinés en temps réel, **sons et musique
synthwave générés par synthèse** au lancement (aucun fichier audio), interface entièrement
en français.

---

## Lancement rapide (Linux)

```bash
tar xzf noyau-neon-linux.tar.gz
cd noyau-neon
./play.sh
```

`./play.sh` (alias : `./lancer.sh`) :

1. vérifie que Python 3.8+ est installé ;
2. utilise `pygame` / `numpy` s'ils sont déjà installés sur le système ;
3. sinon, crée **une seule fois** un environnement local `.venv/` dans le dossier du jeu et y
   installe `requirements.txt` (`pygame-ce`, `numpy`) — rien n'est installé ailleurs ;
4. lance le jeu.

Options utiles (à ajouter après `./play.sh`) :

| Option | Effet |
|---|---|
| `--plein-ecran` / `--fenetre` | démarrer en plein écran / forcer le fenêtré |
| `--muet` | désactiver complètement l'audio |
| `--vague N` | commencer directement à la vague N (entraînement) |
| `--demo` | mode démo : l'IA joue toute seule |
| `--ips` | afficher les images par seconde |
| `--help` | toutes les options |

La fenêtre (1280×720) est redimensionnable : l'image est mise à l'échelle en
conservant le ratio. **F11** bascule en plein écran.

---

## Contrôles

Le jeu accepte **en permanence** ZQSD (AZERTY), WASD (QWERTY) **et** les flèches, par code
de touche *et* par position physique : aucune configuration n'est nécessaire. Le sélecteur
**AZERTY / QWERTY** (menu principal, menu pause ou touche **Tab**) adapte simplement
l'affichage des touches à l'écran. Au premier lancement, la disposition est devinée d'après la
langue du système (français → AZERTY).

| Action | AZERTY | QWERTY |
|---|---|---|
| Se déplacer | **Z Q S D** ou flèches | **W A S D** ou flèches |
| Viser | souris | souris |
| Tirer | clic gauche maintenu | clic gauche maintenu |
| Dash (invincible) | Espace / Maj / clic droit | Espace / Maj / clic droit |
| PURGE (jauge pleine) | E / clic molette | E / clic molette |
| Tir auto (jouer au clavier seul) | F | F |
| Pause | Échap / P | Échap / P |
| Disposition AZERTY ⇄ QWERTY | Tab | Tab |
| Musique / effets sonores | M / N | M / N |
| Effet CRT / plein écran | C / F11 | C / F11 |
| Choisir un patch | 1 2 3 (sans Maj), ←/→ + Entrée, clic | idem |

Dans les menus : **Z/S**, **W/S** ou **↑/↓** pour naviguer, **Entrée** pour valider.

> Jouer **au clavier seul** : active le **tir auto** (F) — le vaisseau vise et tire tout seul
> sur le virus le plus proche, tu te concentres sur l'esquive et les dashs.

---

## Mécaniques

- **Vagues** : chaque vague annonce ses apparitions (cibles clignotantes) avant de faire
  surgir les virus. Les vagues s'allongent et les virus deviennent plus résistants et rapides.
- **Bestiaire** :
  - *Ver* — rapide, fonce sur toi en ondulant ;
  - *Fork bomb* — se divise en deux mini-forks à sa mort (dès la vague 2) ;
  - *Cheval de Troie* — lent et blindé, libère 3 vers quand il tombe (vague 3) ;
  - *Spyware* — garde ses distances et te tire dessus (vague 4) ;
  - *Ransomware* — se verrouille sur toi (ligne pointillée rouge) puis charge (vague 6).
- **Boss** toutes les 5 vagues, avec barre de vie, salves circulaires, spirales de
  projectiles, invocation de vers et charges télégraphiées. Il s'énerve sous 50 % de vie.
- **Dash** : courte ruée qui rend **invincible** (traverse virus et projectiles) ; jauge de
  recharge dans le HUD.
- **Combos** : chaque élimination dans les 2,6 s prolonge le combo ; tous les 8 kills le
  multiplicateur de score augmente (**×8 max**). Encaisser un coup remet le combo à zéro.
- **Octets** : les virus lâchent des octets (score + charge de PURGE) et parfois un **patch
  de soin** (+1 intégrité).
- **PURGE** (E) : quand la jauge est pleine, onde de choc qui détruit les virus proches et
  efface tous les projectiles ennemis.
- **Patchs entre les vagues** (choix 1 parmi 3, cumulables jusqu'à leur niveau max) :
  Overclock (cadence), Payload renforcé (dégâts), Multi-thread (tir en éventail),
  Perforation, Bus rapide (vitesse), Redondance RAID (intégrité max + soin), Saut de contexte
  (recharge du dash), Pare-feu (bouclier régénérant), Ricochet, Daemon orbital (drone),
  Exploit critique, Aimant à octets, Antivirus heuristique (PURGE plus rapide).
- **Meilleurs scores** : top 10 persistant avec saisie du nom, sauvegardé dans
  `~/.local/share/noyau-neon/scores.json` (ou `$XDG_DATA_HOME/noyau-neon/`). Les réglages
  (disposition, musique, CRT…) sont dans `settings.json` au même endroit. Un fichier
  corrompu ou un dossier non inscriptible n'empêche jamais de jouer.

---

## Dépendances

- Linux avec une session graphique (X11 ou Wayland via XWayland/SDL).
- **Python 3.8+** (avec le module `venv` si pygame n'est pas déjà installé).
- `pygame-ce` ≥ 2.4 (ou `pygame` 2.x) et `numpy` — installés automatiquement par
  `./play.sh` dans `.venv/` (connexion Internet nécessaire la première fois).
- Optionnel : une carte son. **Sans périphérique audio, le jeu tourne simplement en silence**
  (un message discret l'indique sur l'écran titre).

Installation des prérequis système si besoin :

```bash
# Debian / Ubuntu / Mint
sudo apt install python3 python3-venv
# Fedora
sudo dnf install python3
# Arch / Manjaro
sudo pacman -S python
```

Alternative sans venv : `sudo apt install python3-pygame python3-numpy` puis `./play.sh`.

---

## Dépannage

| Problème | Solution |
|---|---|
| `Impossible de créer l'environnement virtuel` | `sudo apt install python3-venv`, puis `rm -rf .venv && ./play.sh` |
| `Installation de pygame-ce / numpy impossible` | vérifier la connexion Internet, ou installer `python3-pygame python3-numpy` via le gestionnaire de paquets |
| `Aucun affichage graphique détecté` | lancer depuis la session de bureau (pas en SSH sans `-X`) ; le lanceur le signale avant d'installer quoi que ce soit |
| Pas de son | vérifier le volume / PulseAudio / PipeWire ; le jeu fonctionne quand même. `--muet` pour couper totalement l'audio |
| Saccades | désactiver l'effet CRT (**C**) ; jouer en fenêtré ; `--ips` pour mesurer |
| Écran noir sous Wayland | `SDL_VIDEODRIVER=x11 ./play.sh` |
| Les touches ne répondent pas | cliquer dans la fenêtre pour lui donner le focus (le jeu se met en pause s'il perd le focus) |
| Réinitialiser les scores / réglages | `rm -rf ~/.local/share/noyau-neon` |
| Forcer la réinstallation de l'environnement | `rm -rf .venv && NOYAU_FORCER_VENV=1 ./play.sh` |

---

## Pour les curieux : tests

```bash
.venv/bin/python -m pip install pytest      # ou pip install pytest
.venv/bin/python -m pytest -q tests          # contrôles, collisions, vagues, boss, scores, audio, HUD, redimensionnement…
xvfb-run -a ./play.sh --autotest /tmp/captures   # partie complète simulée + captures PNG
```

Structure :

```
noyau-neon/
├── play.sh              lanceur (lancer.sh = alias)
├── requirements.txt
├── README.md
├── noyau_neon/
│   ├── app.py           boucle, états, menus, pilote auto et scénario d'autotest
│   ├── world.py         logique pure : joueur, virus, boss, vagues, patchs, combos
│   ├── render.py        rendu néon, HUD, écrans, effet CRT
│   ├── audio.py         synthèse des sons et de la musique (numpy) + repli silencieux
│   ├── controls.py      AZERTY / QWERTY / flèches (keycodes + scancodes)
│   ├── scores.py        meilleurs scores et réglages (~/.local/share/noyau-neon)
│   └── assets/fonts/    Orbitron, Chakra Petch, VT323 (SIL OFL 1.1), DejaVu Sans
└── tests/test_jeu.py
```

Polices : Orbitron, Chakra Petch et VT323 sous licence SIL Open Font License 1.1, DejaVu Sans
sous licence libre Bitstream Vera/DejaVu (textes de licence dans `noyau_neon/assets/fonts/`).

Bon courage, et que le noyau tienne ! 🛡️
