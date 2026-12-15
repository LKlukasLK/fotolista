# FotoLista

Web que revisa la foto de un anuncio de segunda mano antes de publicarlo. Subes la foto, dices qué vendes y te responde
**Lista para publicar**, **Se puede mejorar** o **Repite la foto**, con consejos concretos.

## Qué comprueba

| Comprobación | Cómo |
|---|---|
| Luz, enfoque y tamaño | OpenCV: media de gris y varianza del laplaciano por zonas |
| Si se ve el artículo y es lo que anuncias | CLIP (ViT-B/32) compara la foto con descripciones de 13 categorías, sin entrenamiento propio |
| Si se lee un teléfono, un correo o una web | RapidOCR y expresiones regulares |

Los problemas graves (muy oscura, borrosa, otro artículo, datos de contacto) piden repetir la foto. Los leves solo
dan un consejo. Si CLIP no está seguro, pide una foto más clara en lugar de decir que la categoría está mal.

## Instalación

Necesita Python 3.12 o posterior. La primera foto tarda más porque se descarga CLIP (unos 600 MB).

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Abre <http://127.0.0.1:7860>. Las fotos se analizan en tu ordenador.

## Resultados

Medido con 63 fotos públicas: 35 para elegir los umbrales (ajuste) y 28 reservadas para comprobarlos (examen).

| Prueba | Ajuste | Examen |
|---|---|---|
| Reconoce la categoría | 33 de 35 | 28 de 28 |
| No rechaza una foto correcta | 27 de 29 | 22 de 22 |
| Avisa si la categoría no coincide | 29 de 29 | 22 de 22 |
| Detecta la foto oscurecida | 34 de 35 | 28 de 28 |
| Detecta la foto desenfocada | 35 de 35 | 28 de 28 |
| Encuentra teléfono y correo | 34 de 35 | 28 de 28 |
| Rechaza si no hay artículo | 6 de 6 | 6 de 6 |

Tarda unos 0,8 s por foto en un procesador de 2 núcleos, sin tarjeta gráfica.

**Cómo leer estas cifras.** Son pocas fotos, y descarté 13 de las 76 iniciales por ser ambiguas antes de medir. La
oscuridad, el desenfoque y los carteles con teléfono se añadieron por programa. Con fotos reales de móvil los aciertos
serán menores.

Para repetirlo:

```bash
git clone --depth 1 https://github.com/EliSchwartz/imagenet-sample-images
python evaluar.py imagenet-sample-images examen
pip install pytest && pytest
```

## Limitaciones

- Una foto movida o desenfocada solo en parte puede pasar por buena.
- Solo conoce las 13 categorías de `analisis.py`. Se añaden escribiendo una línea más en `CATEGORIAS`.
- No detecta fotos con demasiada luz, para no rechazar las que tienen fondo blanco.

## Archivos

| Archivo | Qué hace |
|---|---|
| `analisis.py` | Medidas, modelos y decisión |
| `app.py` | Web con Gradio |
| `evaluar.py`, `etiquetas.csv` | Medición de aciertos |
| `test_analisis.py` | Pruebas de las reglas, sin descargar modelos |
