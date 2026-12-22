# Agente de contenido IG: Corvus Talent

Genera carruseles y posts de cita con la marca de Corvus. No publica nada: deja PNG, spec y caption para revisar.

## Setup (una vez)
```bash
cd tools/ig-agent
pip install -r requirements.txt
```
Fuentes: `sudo apt install fonts-dejavu-core` o definí `CORVUS_FONT_DIR` con la carpeta de las fuentes.
API key: `export ANTHROPIC_API_KEY=...` con tu propia key. No la subas al repo.

## Uso
```bash
# Probar el render sin API
python agent.py renderizar --spec ejemplo_spec_carrusel.json

# Carrusel completo (genera contenido + renderiza)
python agent.py generar --tipo carrusel --tema "Cómo preparar una entrevista técnica"

# Cita (queda pendiente de verificación)
python agent.py generar --tipo cita --tema "Esfuerzo y búsqueda laboral"
# Verificá la cita y poné "verificada": true en spec.json, y después:
python agent.py renderizar --spec out/<carpeta>/spec.json
```

## Flujo recomendado
1. Generar. 2. Revisar `spec.json` y las imágenes. 3. Ajustar el JSON si hace falta y volver a renderizar. 4. Publicar a mano en Instagram.

## Reglas que hace cumplir
- Carrusel de 6 slides con roles fijos.
- Cita de pensador solo con `verificada: true` (protocolo de fidelidad de `marca-y-plan-ig.md`).
- Máximo 5 hashtags: 2 fijos + hasta 3 temáticos.
- Sin emojis en las imágenes; sí en el caption.
- Si un texto no entra en el slide, falla con un mensaje claro en vez de cortar texto.

## Notas
- Agregá `tools` a `.vercelignore` para que Vercel no publique estos archivos.
- Cada generación consume créditos de la API de Anthropic.
- Cuando llegue el branding del diseñador, actualizá solo `brand.py`.
