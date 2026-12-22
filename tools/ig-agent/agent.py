python
"""Agente de contenido IG de Corvus Talent.

  python agent.py generar --tipo carrusel --tema "4 errores en tu CV de IT"
  python agent.py generar --tipo cita --tema "Esfuerzo y búsqueda laboral" --notas "..."
  python agent.py renderizar --spec out/<carpeta>/spec.json

No publica nada: deja los PNG y el caption listos para revisar."""
import argparse
import datetime
import json
import os
import re
import sys
import unicodedata

from brand import HASHTAGS_FIJOS, MAX_HASHTAGS
from render import ErrorDiseno, renderizar

MODELO = os.environ.get("CORVUS_IG_MODEL", "claude-sonnet-4-6")
CAPTION_MAX = 2200
ROLES_CARRUSEL = ["portada", "contenido", "contenido", "contenido", "contenido", "cierre"]
EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")

SYSTEM = """Sos el redactor de contenido de Instagram de Corvus Talent, consultoría de RRHH B2C para profesionales de IT en búsqueda laboral en Argentina. Escribí en español rioplatense (voseo), tono directo, práctico y cercano. Respondé SOLO con JSON válido, sin texto antes ni después.

Reglas de marca:
- Carrusel educativo: exactamente 6 slides: 1 "portada", 4 "contenido" y 1 "cierre".
- Títulos cortos (máximo 2 líneas, unas 8 palabras). Párrafos de 2 o 3 líneas.
- Sin emojis dentro de los slides: la fuente no los renderiza. Los emojis sí van en el caption.
- "acento" es una o dos palabras EXACTAS del título que se resaltan en color.
- La portada lleva "kicker" corto (ej. "CV · IT"). Los slides de contenido llevan "numero" ("01" a "04") y "kicker_izq" (ej. "ERROR 01").
- Card opcional en contenido: {"titulo", "cuerpo", "color"} con color "verde" (buena práctica), "rojo" (error), "amarillo" (advertencia) o "slate" (tip neutro).
- Caption: gancho en la primera línea; 4 o 5 puntos numerados con "01 → ..."; una línea "🔖 Guardá este carrusel..."; CTA fija: "¿Querés que revisemos tu CV? Escribinos por DM y te damos feedback gratis en las primeras 24hs." y "📩 corvus.talent@gmail.com".
- Hashtags: devolvé SOLO los temáticos, máximo 3 (ej. "#CV", "#LinkedIn", "#BúsquedaLaboral"). Los fijos los agrega el sistema.
- Tipo "cita": una cita de un pensador real que conocés con certeza literal, con obra y verso o capítulo exactos. Si no estás seguro de la fidelidad, elegí otra. Siempre devolvé "verificada": false. No inventes atribuciones.

Formato carrusel:
{"tipo":"carrusel","tema":"...","slides":[...],"caption":"...","hashtags":["#..."]}
Formato cita:
{"tipo":"cita","tema":"...","cita":{"texto":"...","autor":"NOMBRE","fuente":"Obra, verso o capítulo","acento":"...","verificada":false},"caption":"...","hashtags":["#..."]}"""


def _pedir(tipo, tema, notas, problemas):
    from anthropic import Anthropic  # solo hace falta para generar

    partes = [f"Tipo: {tipo}", f"Tema: {tema}"]
    if notas:
        partes.append(f"Notas del fundador: {notas}")
    if problemas:
        partes.append("La versión anterior tenía estos problemas, corregilos:\n- " + "\n- ".join(problemas))
    resp = Anthropic().messages.create(
        model=MODELO,
        max_tokens=4000,
        system=SYSTEM,
        messages=[{"role": "user", "content": "\n".join(partes)}],
    )
    texto = "".join(b.text for b in resp.content if b.type == "text")
    m = re.search(r"\{.*\}", texto, re.S)
    if not m:
        raise ValueError("El modelo no devolvió JSON.")
    return json.loads(m.group(0))


def _textos(spec):
    if spec["tipo"] == "cita":
        return [spec["cita"].get("texto", ""), spec["cita"].get("fuente", "")]
    out = []
    for s in spec["slides"]:
        out += [s.get(k, "") for k in ("titulo", "subtitulo", "parrafo", "texto", "cta")]
        if s.get("card"):
            out += [s["card"].get("titulo", ""), s["card"].get("cuerpo", "")]
    return out


def validar(spec):
    """Corrige los hashtags y devuelve la lista de problemas que quedan."""
    if spec.get("tipo") not in ("carrusel", "cita"):
        return ["tipo debe ser 'carrusel' o 'cita'"]
    errores = []

    fijos = {h.lower() for h in HASHTAGS_FIJOS}
    temas = [h.strip() for h in spec.get("hashtags", []) if h.strip().startswith("#")]
    temas = [h for h in temas if h.lower() not in fijos][: MAX_HASHTAGS - len(HASHTAGS_FIJOS)]
    spec["hashtags"] = HASHTAGS_FIJOS + temas

    caption = spec.get("caption") or ""
    if not caption:
        errores.append("falta caption")
    elif len(caption) + len(" ".join(spec["hashtags"])) + 4 > CAPTION_MAX:
        errores.append("caption + hashtags superan los 2200 caracteres de Instagram")

    if spec["tipo"] == "carrusel":
        slides = spec.get("slides", [])
        if [s.get("rol") for s in slides] != ROLES_CARRUSEL:
            errores.append(f"el carrusel debe tener 6 slides con roles {ROLES_CARRUSEL}")
        for s in slides:
            if not s.get("titulo"):
                errores.append("hay un slide sin título")
            if s.get("acento") and s["acento"] not in s.get("titulo", ""):
                errores.append(f"el acento '{s['acento']}' no está en el título")
    else:
        c = spec.get("cita") or {}
        for k in ("texto", "autor", "fuente"):
            if not c.get(k):
                errores.append(f"falta cita.{k}")
        if c.get("acento") and c["acento"] not in c.get("texto", ""):
            errores.append("el acento de la cita no está en el texto")

    for t in _textos(spec):
        if EMOJI.search(t):
            errores.append(f"hay un emoji en un slide: '{t[:40]}'")
    return errores


def _generar(tipo, tema, notas):
    problemas, spec = [], {}
    for _ in range(2):  # un reintento con los problemas señalados
        spec = _pedir(tipo, tema, notas, problemas)
        spec["tipo"] = tipo
        problemas = validar(spec)
        if not problemas:
            break
    return spec, problemas


def _guardar(spec, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "spec.json"), "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    with open(os.path.join(carpeta, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(spec["caption"].rstrip() + "\n\n" + " ".join(spec["hashtags"]) + "\n")


def _slug(texto):
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50]


def cmd_generar(a):
    salida = a.salida or os.path.join("out", f"{datetime.date.today():%Y-%m-%d}-{_slug(a.tema)}")
    spec, problemas = _generar(a.tipo, a.tema, a.notas)
    _guardar(spec, salida)  # se guarda aunque falle, para que lo revises
    if problemas:
        print("El agente no cumplió todas las reglas. Revisá spec.json:")
        for p in problemas:
            print(f" - {p}")
        return 1
    if spec["tipo"] == "cita":
        print(f"Cita guardada en {salida}/spec.json.")
        print('Verificá obra y verso y poné "verificada": true. Después corré:')
        print(f"  python agent.py renderizar --spec {salida}/spec.json")
        return 0
    archivos = renderizar(spec, salida)
    print(f"Listo: {len(archivos)} imágenes + caption.txt en {salida}")
    return 0


def cmd_renderizar(a):
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    problemas = validar(spec)
    if problemas:
        for p in problemas:
            print(f" - {p}")
        return 1
    carpeta = os.path.dirname(os.path.abspath(a.spec))
    archivos = renderizar(spec, carpeta)
    print(f"Listo: {len(archivos)} imágenes en {carpeta}")
    return 0


def main():
    p = argparse.ArgumentParser(description="Agente de contenido IG de Corvus Talent")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generar")
    g.add_argument("--tipo", choices=["carrusel", "cita"], required=True)
    g.add_argument("--tema", required=True)
    g.add_argument("--notas", default="")
    g.add_argument("--salida")
    r = sub.add_parser("renderizar")
    r.add_argument("--spec", required=True)
    a = p.parse_args()
    try:
        return cmd_generar(a) if a.cmd == "generar" else cmd_renderizar(a)
    except ErrorDiseno as e:
        print(f"Error de diseño: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
