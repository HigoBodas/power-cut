"""Acha programas externos (ffmpeg, ffprobe) mesmo quando o app abre sem o PATH do terminal."""
from __future__ import annotations

import os
import shutil

PASTAS = ("/opt/homebrew/bin", "/usr/local/bin")


def achar(nome: str) -> str:
    achado = shutil.which(nome)
    if achado:
        return achado
    for pasta in PASTAS:
        caminho = os.path.join(pasta, nome)
        if os.path.isfile(caminho) and os.access(caminho, os.X_OK):
            return caminho
    raise RuntimeError(f"{nome} não encontrado — instale com brew install ffmpeg")
