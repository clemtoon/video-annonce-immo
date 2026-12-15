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
