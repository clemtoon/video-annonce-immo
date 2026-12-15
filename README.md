# Vidéo d'annonce immobilière

Transforme une annonce SeLoger enregistrée (Ctrl+S → « Page web complète ») en vidéo carrée 1080×1080.

**Utilisation :** https://clemtoon.github.io/video-annonce-immo/ — glisser le fichier `.html`, ajuster les textes, « Créer la vidéo ».

## Modifier la page

- `web/app.html` : interface et rendu vidéo (canvas + MediaRecorder)
- `web/parse.js` : lecture de la page SeLoger (test : `node web/test_parse.js <page.html> <annonce.json>`)
- `assets/` : logo, portrait, coordonnées (`agent.json`), musique (`music.mp3`)

Après une modification : `py web/build.py` (régénère `index.html`), puis commit + push.

## Version Python (hors ligne)

`py faire_video.py <page.html | dossier>` → photos + `annonce.json` + `video.mp4` (`scrape.py` puis `render.py`, ffmpeg via `pip install imageio-ffmpeg pillow requests`).

## Retours (tickets GitHub)

L'espace « Vos retours » de la page crée un ticket (issue) dans ce dépôt. La clé GitHub n'est publiée que chiffrée avec un mot de passe (`web/retours.json`) ; sans ce fichier, l'espace est masqué.

1. Créer une clé « fine-grained » : https://github.com/settings/personal-access-tokens/new — dépôt : uniquement `video-annonce-immo`, permission **Issues : Read and write**.
2. Copier la clé (bouton copier de GitHub), puis `node web/cle_retours.js` : il lit la clé dans le presse-papiers et demande le mot de passe (10 caractères ou plus), puis `py web/build.py`, commit et push de `web/retours.json` et `index.html`.
3. Donner le mot de passe à la personne qui envoie les retours (la page le retient ensuite).

Changer de mot de passe ou de clé : relancer l'étape 2.
