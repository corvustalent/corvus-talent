python
"""Tokens de marca de Corvus Talent.
Cuando llegue el branding del diseñador, cambiá SOLO este archivo."""
import os

from PIL import ImageFont

W = H = 1080
MARGEN = 60
MARCA = "CORVUS TALENT"
HANDLE = "@corvustalent"
FIRMA = ("Alejandro Leitner", "IT Recruiter · Corvus Talent")
HASHTAGS_FIJOS = ["#CorvusTalent", "#TalentoCertero"]
MAX_HASHTAGS = 5

COLORES = {
    "navy": "#0A1628",
    "navy2": "#19273B",
    "navy3": "#152132",
    "slate": "#8FA8C8",
    "white": "#FFFFFF",
    "gray": "#BABDC2",
    "muted": "#656D78",
    "green": "#4ADE80",
    "yellow": "#FBBF24",
    "red": "#F87171",
}

# Color de la card según el spec (verde, rojo, amarillo, slate)
CARD_COLORES = {"verde": "green", "rojo": "red", "amarillo": "yellow", "slate": "slate"}

FUENTE_DIR = os.environ.get("CORVUS_FONT_DIR", "/usr/share/fonts/truetype/dejavu")
ARCHIVOS_FUENTE = {
    "bold": "DejaVuSans-Bold.ttf",
    "regular": "DejaVuSans.ttf",
    "oblique": "DejaVuSans-Oblique.ttf",
}


def rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fuente(estilo, tamano):
    ruta = os.path.join(FUENTE_DIR, ARCHIVOS_FUENTE[estilo])
    try:
        return ImageFont.truetype(ruta, tamano)
    except OSError:
        return ImageFont.load_default(size=tamano)
