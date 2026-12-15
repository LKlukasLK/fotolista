"""Revisa la foto de un anuncio: calidad, contenido y datos de contacto a la vista."""
import os
import re
from functools import cache

import cv2
import numpy as np
from PIL import Image, ImageOps

# Umbrales elegidos con la mitad de «ajuste» de evaluar.py; la otra mitad no se usó para elegirlos.
BRILLO_MINIMO = 40       # media de gris (0-255) por debajo de la cual la foto no se aprovecha
BRILLO_JUSTO = 75
NITIDEZ_MINIMA = 100     # varianza del laplaciano en la zona más enfocada
NITIDEZ_JUSTA = 500
LADO_MINIMO = 320        # píxeles del lado corto
SEGURIDAD_MINIMA = 0.5   # probabilidad de CLIP para fiarse de lo que ve

SIN_ARTICULO = "Sin artículo"
# CLIP entiende mejor el inglés: cada categoría se describe con varios ejemplos y cuenta el que más se parece.
CATEGORIAS = {
    "Ropa": ["clothing", "a jacket", "a shirt", "a dress", "trousers"],
    "Calzado": ["shoes", "sneakers", "boots", "sandals"],
    "Móvil": ["a mobile phone", "a smartphone"],
    "Ordenador": ["a laptop computer", "a desktop computer", "a computer monitor", "a computer keyboard"],
    "Cámara": ["a photo camera", "a camera lens"],
    "Mueble": ["furniture", "a chair", "a table", "a sofa", "a wardrobe", "a bookcase"],
    "Bicicleta": ["a bicycle"],
    "Libro": ["a book", "a comic book", "a book cover"],
    "Juguete": ["a toy", "a teddy bear", "a jigsaw puzzle", "a board game"],
    "Instrumento musical": ["a musical instrument", "a guitar", "a piano", "a drum", "a saxophone"],
    "Electrodoméstico": ["a home appliance", "a washing machine", "a refrigerator", "a toaster", "a vacuum cleaner"],
    "Bolso o mochila": ["a handbag", "a backpack", "a wallet"],
    "Reloj": ["a wristwatch", "a clock"],
    SIN_ARTICULO: ["a landscape", "the sea", "a dog", "a cat", "a wild animal", "food", "a selfie", "a screenshot of a website"],
}

CONTACTO = {
    "un correo": re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I),
    "un teléfono": re.compile(r"(?<!\d)(?:(?:\+|00)34[ .-]?)?[6789](?:[ .-]?\d){8}(?!\d)"),
    "una web": re.compile(r"\b(?:https?://|www\.)\S+", re.I),
}


def medir_calidad(foto):
    """Brillo, nitidez y lado corto de una imagen PIL."""
    lado = min(foto.size)
    copia = foto.convert("L")
    copia.thumbnail((1024, 1024))
    gris = np.asarray(copia)
    laplaciano = cv2.Laplacian(gris, cv2.CV_64F)
    # Por zonas: un artículo enfocado sobre un fondo liso o desenfocado es una buena foto.
    zonas = [z.var() for fila in np.array_split(laplaciano, 6) for z in np.array_split(fila, 6, axis=1)]
    return {"brillo": float(gris.mean()), "nitidez": float(np.percentile(zonas, 90)), "lado": lado}


@cache
def cargar_clip():
    import open_clip
    import torch

    nombre = "ViT-B-32-quickgelu"
    # CLIP_PESOS permite usar un archivo ya descargado.
    modelo, _, preparar = open_clip.create_model_and_transforms(
        nombre, pretrained=os.getenv("CLIP_PESOS", "laion400m_e32"))
    modelo.eval()
    tokenizar = open_clip.get_tokenizer(nombre)
    with torch.no_grad():
        textos = []
        for ejemplos in CATEGORIAS.values():
            textos.append(modelo.encode_text(tokenizar([f"a photo of {e}" for e in ejemplos]), normalize=True))
    return modelo, preparar, textos


def reconocer(foto):
    """Probabilidad de cada categoría, según el parecido entre la foto y los textos."""
    import torch

    modelo, preparar, textos = cargar_clip()
    with torch.no_grad():
        imagen = modelo.encode_image(preparar(foto).unsqueeze(0), normalize=True)
        parecidos = torch.stack([(imagen @ t.T).max() for t in textos])
        probabilidades = (modelo.logit_scale.exp() * parecidos).softmax(-1)
    return dict(zip(CATEGORIAS, probabilidades.tolist()))


@cache
def cargar_ocr():
    from rapidocr import RapidOCR
    return RapidOCR(params={"Global.log_level": "error"})


def leer_texto(foto):
    resultado = cargar_ocr()(cv2.cvtColor(np.asarray(foto), cv2.COLOR_RGB2BGR))
    return list(resultado.txts or [])


def buscar_contacto(textos):
    """Tipos de datos de contacto que aparecen en las líneas leídas."""
    return [tipo for tipo, patron in CONTACTO.items() if any(patron.search(t) for t in textos)]


def decidir(calidad, categorias, contacto, anunciada):
    """Devuelve (decisión, consejos). Los problemas graves piden repetir la foto; los leves, mejorarla."""
    graves, leves = [], []

    if calidad["brillo"] < BRILLO_MINIMO:
        graves.append("Está demasiado oscura. Hazla cerca de una ventana o enciende la luz.")
    elif calidad["brillo"] < BRILLO_JUSTO:
        leves.append("Está algo oscura. Con más luz se verá mejor.")
    if calidad["nitidez"] < NITIDEZ_MINIMA:
        graves.append("Está borrosa. Apoya el móvil y toca la pantalla para enfocar.")
    elif calidad["nitidez"] < NITIDEZ_JUSTA:
        leves.append("Le falta algo de nitidez. Limpia la lente y enfoca el artículo.")
    if calidad["lado"] < LADO_MINIMO:
        leves.append(f"Es pequeña ({calidad['lado']} px en el lado corto). Sube la original.")

    vista = max(categorias, key=categorias.get)
    if graves:
        pass  # en una foto oscura o borrosa no hay que fiarse de lo que se reconoce
    elif categorias[vista] < SEGURIDAD_MINIMA:
        leves.append("No se reconoce bien el artículo. Acércate y quita lo que lo tape.")
    elif vista == SIN_ARTICULO:
        graves.append("No parece que salga ningún artículo en venta.")
    elif vista != anunciada:
        graves.append(f"Parece «{vista}», pero lo anuncias como «{anunciada}».")

    if contacto:
        graves.append(f"Se lee {' y '.join(contacto)}. Tápalo para proteger tus datos.")

    decision = "Repite la foto" if graves else "Se puede mejorar" if leves else "Lista para publicar"
    return decision, graves + leves


def analizar(foto: Image.Image, anunciada):
    foto = ImageOps.exif_transpose(foto).convert("RGB")  # los móviles guardan el giro aparte
    calidad, categorias = medir_calidad(foto), reconocer(foto)
    decision, consejos = decidir(calidad, categorias, buscar_contacto(leer_texto(foto)), anunciada)
    return {"decision": decision, "consejos": consejos, "calidad": calidad, "categorias": categorias}
