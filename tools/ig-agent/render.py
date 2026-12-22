python
"""Render de slides 1080x1080 con los tokens de brand.py.
No dibuja emojis: la fuente no los tiene."""
import os

from PIL import Image, ImageDraw

from brand import CARD_COLORES, COLORES, FIRMA, H, HANDLE, MARCA, MARGEN, W, fuente, rgb


class ErrorDiseno(Exception):
    """El contenido no entra en el slide o falta un requisito de publicación."""


LIMITE_INFERIOR = H - 120


def _fondo():
    return Image.new("RGB", (W, H), rgb(COLORES["navy"]))


def _limpiar(palabra):
    return palabra.strip(".,;:¿?¡!\"'“”«»()").lower()


def _wrap(draw, texto, font, ancho):
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if draw.textlength(prueba, font=font) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def _texto(draw, texto, font, x, y, ancho, color, lh,
           acento=None, color_acento=None, max_y=None):
    """Dibuja con wrap, resalta las palabras del acento y devuelve la y final."""
    resaltar = {_limpiar(p) for p in (acento or "").split() if p}
    for linea in _wrap(draw, texto, font, ancho):
        cx = x
        for i, palabra in enumerate(linea.split(" ")):
            if i:
                cx += draw.textlength(" ", font=font)
            es_acento = color_acento and _limpiar(palabra) in resaltar
            draw.text((cx, y), palabra, font=font, fill=rgb(color_acento if es_acento else color))
            cx += draw.textlength(palabra, font=font)
        y += lh
    if max_y is not None and y > max_y:
        raise ErrorDiseno(f"El texto no entra en el slide: '{texto[:50]}...'")
    return y


def _kicker(d, izquierda, derecha):
    f = fuente("bold", 18)
    d.text((MARGEN, 56), izquierda, font=f, fill=rgb(COLORES["muted"]))
    dw = d.textlength(derecha, font=f)
    d.text((W - MARGEN - dw, 56), derecha, font=f, fill=rgb(COLORES["muted"]))


def _footer(d, n, total):
    f = fuente("regular", 19)
    d.text((MARGEN, H - 60), HANDLE, font=f, fill=rgb(COLORES["slate"]))
    pg = f"{n}/{total}"
    pw = d.textlength(pg, font=f)
    d.text((W - MARGEN - pw, H - 60), pg, font=f, fill=rgb(COLORES["muted"]))


def _card(d, x, y, ancho, titulo, cuerpo, color):
    f_t, f_c, lh = fuente("bold", 26), fuente("regular", 22), 30
    alto = 56 + len(_wrap(d, cuerpo, f_c, ancho - 40)) * lh + 24
    d.rounded_rectangle([x, y, x + ancho, y + alto], radius=10, fill=rgb(COLORES["navy2"]))
    borde = COLORES[CARD_COLORES.get(color, "slate")]
    d.rounded_rectangle([x, y, x + 4, y + alto], radius=2, fill=rgb(borde))
    d.text((x + 20, y + 18), titulo, font=f_t, fill=rgb(COLORES["white"]))
    _texto(d, cuerpo, f_c, x + 20, y + 56, ancho - 40, COLORES["gray"], lh)
    return y + alto


def _portada(s, n, total):
    img = _fondo()
    d = ImageDraw.Draw(img)
    fk = fuente("bold", 18)
    kicker = s.get("kicker", MARCA)
    pw = d.textlength(kicker, font=fk) + 32
    d.rounded_rectangle([60, 60, 60 + pw, 96], radius=20, fill=rgb(COLORES["navy2"]))
    d.text((76, 67), kicker, font=fk, fill=rgb(COLORES["muted"]))

    pill = "DESLIZÁ"
    dw = d.textlength(pill, font=fk) + 44
    d.rounded_rectangle([60, 110, 60 + dw, 146], radius=20, fill=rgb(COLORES["navy2"]))
    d.text((76, 117), pill, font=fk, fill=rgb(COLORES["slate"]))
    ax, ay = 60 + dw - 28, 128  # flecha dibujada: la fuente no tiene el glifo →
    d.line([(ax, ay), (ax + 12, ay)], fill=rgb(COLORES["slate"]), width=2)
    d.polygon([(ax + 10, ay - 4), (ax + 16, ay), (ax + 10, ay + 4)], fill=rgb(COLORES["slate"]))

    d.text((60, 230), s.get("marca_agua", "TC"), font=fuente("bold", 260), fill=rgb(COLORES["navy3"]))
    y = _texto(d, s["titulo"], fuente("bold", 60), 60, 500, 960, COLORES["white"], 72,
               acento=s.get("acento"), color_acento=COLORES["slate"], max_y=H - 330)
    if s.get("subtitulo"):
        _texto(d, s["subtitulo"], fuente("regular", 30), 60, y + 24, 960,
               COLORES["gray"], 42, max_y=H - 210)
    d.line([(60, H - 200), (W - 60, H - 200)], fill=rgb(COLORES["navy2"]), width=2)
    nombre, cargo = FIRMA
    d.text((60, H - 180), nombre, font=fuente("bold", 24), fill=rgb(COLORES["white"]))
    d.text((60, H - 148), cargo, font=fuente("regular", 20), fill=rgb(COLORES["muted"]))
    _footer(d, n, total)
    return img


def _contenido(s, n, total):
    img = _fondo()
    d = ImageDraw.Draw(img)
    numero = s.get("numero", f"{n - 1:02d}")
    _kicker(d, s.get("kicker_izq", f"PASO {numero}"), MARCA)
    d.text((60, 130), numero, font=fuente("bold", 180), fill=rgb(COLORES["navy3"]))
    y = _texto(d, s["titulo"], fuente("bold", 52), 60, 320, 960, COLORES["white"], 62,
               acento=s.get("acento"), color_acento=COLORES["slate"], max_y=H - 480)
    if s.get("parrafo"):
        y = _texto(d, s["parrafo"], fuente("regular", 28), 60, y + 24, 960,
                   COLORES["gray"], 40, max_y=H - 360)
    if s.get("card"):
        c = s["card"]
        y = _card(d, 60, y + 32, 960, c["titulo"], c["cuerpo"], c.get("color", "slate"))
    if y > LIMITE_INFERIOR:
        raise ErrorDiseno(f"El slide {n} no entra: el contenido llega hasta y={y}")
    _footer(d, n, total)
    return img


def _cierre(s, n, total):
    img = _fondo()
    d = ImageDraw.Draw(img)
    _kicker(d, MARCA, "TALENTO CERTERO")
    d.text((60, 130), s.get("marca_agua", "CT"), font=fuente("bold", 200), fill=rgb(COLORES["navy3"]))
    y = _texto(d, s["titulo"], fuente("bold", 56), 60, 380, 960, COLORES["white"], 68,
               acento=s.get("acento"), color_acento=COLORES["slate"], max_y=H - 480)
    if s.get("texto"):
        y = _texto(d, s["texto"], fuente("regular", 26), 60, y + 24, 960,
                   COLORES["gray"], 38, max_y=H - 360)
    if s.get("cta"):
        y = _card(d, 60, y + 32, 960, "Siguiente paso", s["cta"], "slate")
    if y > LIMITE_INFERIOR:
        raise ErrorDiseno(f"El slide {n} no entra: el contenido llega hasta y={y}")
    _footer(d, n, total)
    return img


def _cita(c):
    if c.get("verificada") is not True:
        raise ErrorDiseno('La cita no está verificada. Revisá obra y verso y poné '
                          '"verificada": true en el spec.')
    img = _fondo()
    d = ImageDraw.Draw(img)
    _kicker(d, "CORVUS TALENT · FILOSOFÍA", c["autor"].upper())
    d.text((60, 150), "\u201C", font=fuente("bold", 260), fill=rgb(COLORES["navy3"]))
    y = _texto(d, c["texto"], fuente("oblique", 44), 60, 400, 960, COLORES["white"], 60,
               acento=c.get("acento"), color_acento=COLORES["slate"], max_y=H - 300)
    _texto(d, c["fuente"], fuente("regular", 22), 60, y + 30, 960,
           COLORES["muted"], 30, max_y=H - 200)
    d.text((60, H - 130), "— Corvus Talent", font=fuente("bold", 26), fill=rgb(COLORES["slate"]))
    _footer(d, 1, 1)
    return img


FUNCIONES = {"portada": _portada, "contenido": _contenido, "cierre": _cierre}


def renderizar(spec, carpeta):
    """Arma todas las imágenes primero y las guarda solo si ninguna falla."""
    os.makedirs(carpeta, exist_ok=True)
    if spec["tipo"] == "cita":
        salida = [("cita.png", _cita(spec["cita"]))]
    else:
        total, tema = len(spec["slides"]), spec.get("tema", "")
        salida = []
        for i, s in enumerate(spec["slides"], 1):
            img = FUNCIONES[s["rol"]]({"tema": tema, **s}, i, total)
            salida.append((f"slide_{i:02d}.png", img))
    for nombre, img in salida:
        img.save(os.path.join(carpeta, nombre))
    return [nombre for nombre, _ in salida]
