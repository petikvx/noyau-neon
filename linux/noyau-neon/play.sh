#!/usr/bin/env bash
# Noyau Néon — lanceur Linux.
# Utilise pygame déjà installé si possible, sinon crée un environnement .venv local.
# Usage : ./play.sh [options du jeu]   (ex. ./play.sh --plein-ecran, ./play.sh --help)
set -euo pipefail

DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$DIR"
VENV="$DIR/.venv"

info() { printf '\033[1;36m[Noyau Néon]\033[0m %s\n' "$*"; }
err()  { printf '\033[1;31m[Noyau Néon] ERREUR :\033[0m %s\n' "$*" >&2; }

# 1) Python 3.8+
PY=""
for cand in python3 python; do
    if command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' 2>/dev/null; then
        PY="$(command -v "$cand")"; break
    fi
done
if [ -z "$PY" ]; then
    err "Python 3.8 ou plus récent est introuvable."
    echo "  Debian/Ubuntu : sudo apt install python3 python3-venv" >&2
    echo "  Fedora        : sudo dnf install python3" >&2
    echo "  Arch          : sudo pacman -S python" >&2
    exit 1
fi

has_deps() { "$1" -c 'import pygame, numpy' >/dev/null 2>&1; }

# Pas de serveur graphique ? On le signale clairement avant toute installation.
if [ -z "${DISPLAY:-}" ] && [ -z "${WAYLAND_DISPLAY:-}" ] && [ -z "${SDL_VIDEODRIVER:-}" ]; then
    err "Aucun affichage graphique détecté (DISPLAY / WAYLAND_DISPLAY vides)."
    echo "  Lance le jeu depuis ta session de bureau, ou teste avec : xvfb-run ./play.sh --images 300" >&2
    exit 1
fi

# 2) Choix de l'interpréteur : venv local existant > système > création du venv
if [ -x "$VENV/bin/python" ] && has_deps "$VENV/bin/python"; then
    RUN="$VENV/bin/python"
elif [ "${NOYAU_FORCER_VENV:-0}" != "1" ] && has_deps "$PY"; then
    RUN="$PY"
else
    info "Première installation : création de l'environnement local .venv (une seule fois)…"
    if [ ! -x "$VENV/bin/python" ]; then
        if ! "$PY" -m venv "$VENV" >/dev/null 2>&1; then
            rm -rf "$VENV"
            err "Impossible de créer l'environnement virtuel."
            echo "  Debian/Ubuntu : sudo apt install python3-venv   (puis relance ./play.sh)" >&2
            exit 1
        fi
    fi
    "$VENV/bin/python" -m pip install --upgrade pip >/dev/null 2>&1 || true
    if ! "$VENV/bin/python" -m pip install -r "$DIR/requirements.txt"; then
        err "Installation de pygame-ce / numpy impossible (connexion Internet ?)."
        echo "  Alternative : sudo apt install python3-pygame python3-numpy" >&2
        exit 1
    fi
    RUN="$VENV/bin/python"
    info "Installation terminée."
fi

export PYGAME_HIDE_SUPPORT_PROMPT=1
info "Lancement avec $("$RUN" -c 'import sys; print(sys.executable)')"
exec "$RUN" -m noyau_neon "$@"
