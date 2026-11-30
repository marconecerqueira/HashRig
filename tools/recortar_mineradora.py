#!/usr/bin/env python3
"""Remove o fundo escuro externo de mineradora.png e recorta a máquina de pé.

Uso:
  python3 tools/recortar_mineradora.py

Requisitos:
  pip install Pillow
"""
from pathlib import Path
from PIL import Image, ImageOps

SRC = Path("minerador/static/mineradora.png")

if not SRC.exists():
    raise SystemExit(f"Arquivo não encontrado: {SRC}")

img = Image.open(SRC).convert("RGBA")
w, h = img.size

# 1) Remove fundo escuro externo (pretos/escuros abaixo de um limiar vira transparente)
pixels = img.load()
for y in range(h):
    for x in range(w):
        r, g, b, a = pixels[x, y]
        # Considera "fundo escuro" quando todos os canais estão abaixo de 60
        if r < 60 and g < 60 and b < 60:
            pixels[x, y] = (0, 0, 0, 0)

# 2) Recorta ao conteúdo não-transparente (bbox da máquina de pé)
alpha = img.getchannel("A")
bbox = alpha.getbbox()
if bbox:
    img = img.crop(bbox)

# Salva de volta (sobrescreve com fundo transparente)
img.save(SRC, format="PNG")
print(f"Recorte concluído: {SRC} ({img.size[0]}x{img.size[1]})")
