"""Mide el programa con fotos públicas: python evaluar.py CARPETA_DE_FOTOS [ajuste|examen]

Fotos: git clone --depth 1 https://github.com/EliSchwartz/imagenet-sample-images
"""
import csv
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import analisis as a


def con_telefono(foto):
    """Pega un cartel con un teléfono y un correo inventados."""
    foto = foto.copy()
    ancho, alto = foto.size
    letra = ImageFont.load_default(size=max(16, ancho // 18))
    lienzo = ImageDraw.Draw(foto)
    lienzo.rectangle((0, alto * 0.72, ancho, alto), fill="white")
    lienzo.multiline_text((ancho * 0.05, alto * 0.75), "Llama al 600 000 000\nventas@ejemplo.com", "black", letra)
    return foto


def evaluar(carpeta, grupo):
    with open(Path(__file__).with_name("etiquetas.csv"), encoding="utf-8") as f:
        filas = [fila for fila in csv.DictReader(f) if fila["grupo"] == grupo]
    cuenta, fallos, tiempos = {}, [], []

    def apuntar(prueba, bien, detalle):
        aciertos, total = cuenta.get(prueba, (0, 0))
        cuenta[prueba] = aciertos + bien, total + 1
        if not bien:
            fallos.append(f"{prueba}: {detalle}")

    for fila in filas:
        foto = Image.open(Path(carpeta) / fila["archivo"]).convert("RGB")
        real, nombre = fila["categoria"], fila["archivo"]
        hay_articulo = real != a.SIN_ARTICULO
        anunciada = real if hay_articulo else "Ropa"
        inicio = time.perf_counter()
        r = a.analizar(foto, anunciada)
        tiempos.append(time.perf_counter() - inicio)
        vista = max(r["categorias"], key=r["categorias"].get)

        apuntar("Reconoce la categoría", vista == real, f"{nombre} es {real}, ve {vista}")
        if hay_articulo:
            apuntar("No rechaza una foto correcta", r["decision"] != "Repite la foto", f"{nombre} {r['consejos']}")
            otra = "Reloj" if real != "Reloj" else "Mueble"
            apuntar("Avisa si la categoría no coincide", a.analizar(foto, otra)["decision"] == "Repite la foto", nombre)
        else:
            apuntar("Rechaza si no hay artículo", r["decision"] == "Repite la foto", nombre)

        oscura = a.medir_calidad(ImageEnhance.Brightness(foto).enhance(0.2))
        apuntar("Detecta la foto oscurecida", oscura["brillo"] < a.BRILLO_MINIMO, f"{nombre} {oscura['brillo']:.0f}")
        borrosa = a.medir_calidad(foto.filter(ImageFilter.GaussianBlur(min(foto.size) / 80)))
        apuntar("Detecta la foto desenfocada", borrosa["nitidez"] < a.NITIDEZ_MINIMA, f"{nombre} {borrosa['nitidez']:.0f}")
        tipos = a.buscar_contacto(a.leer_texto(con_telefono(foto)))
        apuntar("Encuentra teléfono y correo", {"un teléfono", "un correo"} <= set(tipos), f"{nombre} {tipos}")

    print(f"Grupo «{grupo}»: {len(filas)} fotos, {sum(tiempos[1:]) / (len(tiempos) - 1):.2f} s por foto\n")
    print("| Prueba | Aciertos |\n|---|---|")
    for prueba, (aciertos, total) in cuenta.items():
        print(f"| {prueba} | {aciertos} de {total} |")
    print("\nFallos:", *fallos, sep="\n- ")


if __name__ == "__main__":
    evaluar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "examen")
