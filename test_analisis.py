from PIL import Image, ImageDraw, ImageFilter

from analisis import SIN_ARTICULO, buscar_contacto, decidir, medir_calidad

BUENA = {"brillo": 130, "nitidez": 3000, "lado": 1080}
ROPA = {"Ropa": 0.9, "Reloj": 0.05, SIN_ARTICULO: 0.05}


def test_foto_buena():
    assert decidir(BUENA, ROPA, [], "Ropa") == ("Lista para publicar", [])


def test_problema_leve_y_grave():
    assert decidir({**BUENA, "brillo": 60}, ROPA, [], "Ropa")[0] == "Se puede mejorar"
    decision, consejos = decidir({**BUENA, "brillo": 60, "nitidez": 5}, ROPA, [], "Ropa")
    assert decision == "Repite la foto" and len(consejos) == 2


def test_contenido():
    assert decidir(BUENA, ROPA, [], "Reloj")[0] == "Repite la foto"
    assert decidir(BUENA, {"Ropa": 0.1, SIN_ARTICULO: 0.9}, [], "Ropa")[0] == "Repite la foto"
    # Si no está seguro, no acusa de categoría equivocada.
    assert decidir(BUENA, {"Ropa": 0.4, "Reloj": 0.3, SIN_ARTICULO: 0.3}, [], "Reloj")[0] == "Se puede mejorar"


def test_borrosa_no_acusa_de_categoria():
    assert len(decidir({**BUENA, "nitidez": 5}, ROPA, [], "Reloj")[1]) == 1


def test_contacto():
    assert buscar_contacto(["Tel. 600 000 000"]) == ["un teléfono"]
    assert buscar_contacto(["+34 600.00.00.00"]) == ["un teléfono"]
    assert buscar_contacto(["VENTAS@ejemplo.com", "www.ejemplo.com"]) == ["un correo", "una web"]
    assert buscar_contacto(["Talla 42", "REF 1234567890123", "Precio 600 €"]) == []
    assert decidir(BUENA, ROPA, ["un correo"], "Ropa")[0] == "Repite la foto"


def test_calidad():
    nitida = Image.new("RGB", (600, 600), "white")
    lienzo = ImageDraw.Draw(nitida)
    for x in range(0, 600, 20):
        lienzo.line((x, 0, x, 600), "black", 3)
    borrosa = nitida.filter(ImageFilter.GaussianBlur(12))
    assert medir_calidad(nitida)["nitidez"] > 500 > 100 > medir_calidad(borrosa)["nitidez"]
    assert medir_calidad(Image.new("RGB", (400, 300), "black")) == {"brillo": 0, "nitidez": 0, "lado": 300}
