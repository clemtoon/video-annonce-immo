@echo off
chcp 65001 >nul
echo Creation de la video a partir de la derniere annonce du dossier Annonces...
py "%~dp0faire_video.py" %*
pause
