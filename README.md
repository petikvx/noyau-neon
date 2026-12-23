# Noyau Néon

Shooter arcade *roguelite* synthwave : défends le noyau contre les virus, choisis des patchs entre les vagues, affronte un boss toutes les 5 vagues.

Ce dépôt contient :

- **la version web**, jouable dans le navigateur (`public/`) ;
- **la version Linux native** complète (`linux/noyau-neon/`) ;
- **l'archive téléchargeable** `public/noyau-neon-linux.tar.gz`.

## Aperçu

![Écran titre — menu principal](docs/screenshots/01-ecran-titre.png)

| Action en cours | Pause et patchs |
| --- | --- |
| ![Combat — vagues de virus](docs/screenshots/03-action.png) | ![Choix d'amélioration entre deux vagues](docs/screenshots/05-ameliorations.png) |

![Affrontement d'un boss (vague 10)](docs/screenshots/06-boss.png)

Les captures ci-dessus proviennent de la version Linux native (1280×720). Le rendu web (`public/`) est le même à l'écran.

Pour régénérer les images (scénario de test automatique + PNG) :

```bash
cd linux/noyau-neon
xvfb-run -a ./play.sh --autotest ../../docs/screenshots
```

## Version web

Sert le dossier `public/` (Canvas 1280×720, Web Audio, scores dans `localStorage`).

```bash
npm start
```

Puis ouvre `http://127.0.0.1:4173`.

**Jeu en ligne (GitHub Pages)** : [https://petikvx.github.io/noyau-neon/](https://petikvx.github.io/noyau-neon/)

Contrôles : ZQSD / WASD / flèches, souris pour viser, clic gauche pour tirer, Espace / Maj / clic droit pour le dash, E pour la PURGE. Tab bascule l'affichage AZERTY / QWERTY (AZERTY par défaut).

Depuis l'écran titre, le lien discret **Linux natif** permet de télécharger l'archive et rappelle :

```bash
tar -xzf noyau-neon-linux.tar.gz && cd noyau-neon && ./play.sh
```

## Version Linux

Voir `linux/noyau-neon/README.md`.

```bash
cd linux/noyau-neon
./play.sh
```

## Tests

```bash
npm test
```
