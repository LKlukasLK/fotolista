"""FotoLista: web que revisa la foto de un anuncio antes de publicarlo."""
import gradio as gr

from analisis import CATEGORIAS, SIN_ARTICULO, analizar

ICONO = {"Lista para publicar": "✅", "Se puede mejorar": "🟡", "Repite la foto": "❌"}


def revisar(foto, categoria):
    if foto is None or categoria is None:
        raise gr.Error("Sube una foto y elige qué vendes.")
    r = analizar(foto, categoria)
    consejos = "\n".join(f"- {c}" for c in r["consejos"]) or "No he encontrado ningún problema."
    c = r["calidad"]
    medidas = f"Brillo {c['brillo']:.0f} de 255 · Nitidez {c['nitidez']:.0f} · Lado corto {c['lado']} px"
    return f"## {ICONO[r['decision']]} {r['decision']}\n{consejos}\n\n{medidas}", r["categorias"]


with gr.Blocks(title="FotoLista") as web:
    gr.Markdown("# FotoLista\nSube la foto de lo que vendes y comprueba si está lista para el anuncio.")
    with gr.Row():
        with gr.Column():
            foto = gr.Image(type="pil", label="Foto", height=380)
            categoria = gr.Dropdown([c for c in CATEGORIAS if c != SIN_ARTICULO], value=None, label="¿Qué vendes?")
            boton = gr.Button("Revisar foto", variant="primary")
        with gr.Column():
            resultado = gr.Markdown("El resultado aparecerá aquí.")
            vistas = gr.Label(num_top_classes=3, label="Qué se ve en la foto")
    boton.click(revisar, [foto, categoria], [resultado, vistas])

if __name__ == "__main__":
    web.launch()
