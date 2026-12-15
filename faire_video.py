"""Prend la dernière annonce SeLoger enregistrée (Ctrl+S) dans le dossier Annonces et en fait une vidéo."""
import os, sys
from scrape import scrape
from render import render

here = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "Annonces")
os.makedirs(src, exist_ok=True)
folder = scrape(src)
video = render(folder)
print("\nVidéo prête :", video)
os.startfile(os.path.dirname(video))
