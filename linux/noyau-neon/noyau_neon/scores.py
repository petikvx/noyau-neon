"""Meilleurs scores et réglages persistants (~/.local/share/noyau-neon/).
Toutes les erreurs d'E/S sont absorbées : le jeu ne plante jamais à cause
d'un fichier illisible, corrompu ou d'un dossier non inscriptible."""
import json
import os
import tempfile
import time
from pathlib import Path

APP_DIR = "noyau-neon"
MAX_ENTRIES = 10


def data_dir():
    base = os.environ.get("XDG_DATA_HOME")
    if not base:
        base = os.path.join(os.path.expanduser("~"), ".local", "share")
    return Path(base) / APP_DIR


def _atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class ScoreBoard:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "scores.json"
        self.entries = []
        self.error = None
        self.load()

    def load(self):
        self.entries = []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            items = raw.get("scores", []) if isinstance(raw, dict) else raw
            for it in items:
                if isinstance(it, dict) and isinstance(it.get("score"), (int, float)):
                    self.entries.append(dict(
                        nom=str(it.get("nom", "???"))[:12],
                        score=int(it["score"]),
                        vague=int(it.get("vague", 0) or 0),
                        kills=int(it.get("kills", 0) or 0),
                        temps=float(it.get("temps", 0) or 0),
                        date=str(it.get("date", ""))[:16],
                    ))
            self.entries.sort(key=lambda e: -e["score"])
            self.entries = self.entries[:MAX_ENTRIES]
        except FileNotFoundError:
            pass
        except Exception as ex:  # fichier corrompu → on repart de zéro, sans planter
            self.error = "scores illisibles (%s)" % type(ex).__name__
            self.entries = []
        return self.entries

    def best(self):
        return self.entries[0]["score"] if self.entries else 0

    def qualifies(self, score):
        if score <= 0:
            return False
        return len(self.entries) < MAX_ENTRIES or score > self.entries[-1]["score"]

    def add(self, nom, score, vague=0, kills=0, temps=0.0):
        nom = (nom or "").strip()[:12] or "ANONYME"
        e = dict(nom=nom, score=int(score), vague=int(vague), kills=int(kills),
                 temps=round(float(temps), 1), date=time.strftime("%Y-%m-%d %H:%M"))
        self.entries.append(e)
        self.entries.sort(key=lambda x: -x["score"])
        self.entries = self.entries[:MAX_ENTRIES]
        rank = self.entries.index(e) + 1 if e in self.entries else None
        self.save()
        return rank

    def save(self):
        try:
            _atomic_write(self.path, {"version": 1, "scores": self.entries})
            self.error = None
            return True
        except Exception as ex:
            self.error = "sauvegarde impossible (%s)" % type(ex).__name__
            return False


class Settings:
    DEFAULTS = {"disposition": None, "musique": True, "sons": True, "crt": True,
                "plein_ecran": False, "dernier_nom": "JOUEUR", "tir_auto": False}

    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "settings.json"
        self.values = dict(self.DEFAULTS)
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                for k in self.DEFAULTS:
                    if k in raw:
                        self.values[k] = raw[k]
        except Exception:
            pass

    def __getitem__(self, k):
        return self.values.get(k, self.DEFAULTS.get(k))

    def __setitem__(self, k, v):
        self.values[k] = v

    def save(self):
        try:
            _atomic_write(self.path, self.values)
            return True
        except Exception:
            return False
