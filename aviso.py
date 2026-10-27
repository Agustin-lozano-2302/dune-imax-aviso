"""Avisa al celular (vía ntfy) cuando Dune: Parte Tres aparece en la cartelera
del IMAX Theatre de Showcase Norcenter.

Uso:
    python aviso.py            # revisa y avisa solo si encuentra Dune
    python aviso.py --prueba   # además manda un aviso con lo que hay hoy en IMAX

Variables de entorno:
    NTFY_TOPIC      canal de ntfy al que se suscribe el celular (obligatoria)
    GITHUB_OUTPUT   la pone GitHub Actions; ahí se escribe encontrado=true
"""

import os
import re
import sys
import time
import unicodedata
import urllib.request

CARTELERA_URL = "https://www.todoshowcase.com/"
# Bloque de la home con la cartelera de "IMAX THEATRE (Norcenter)".
BLOQUE_IMAX = 'id="cartelera_cine_40219"'
NTFY_URL = "https://ntfy.sh/"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) dune-imax-aviso"


class FormatoCambiado(Exception):
    """La página ya no tiene la forma esperada: hay que revisar el script."""


def descargar(url, intentos=3, espera=20):
    for intento in range(1, intentos + 1):
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(pedido, timeout=30) as respuesta:
                return respuesta.read().decode("utf-8", errors="replace")
        except OSError as error:
            print(f"Intento {intento} falló: {error}", file=sys.stderr)
            if intento == intentos:
                raise
            time.sleep(espera)


def peliculas_imax(html):
    """Devuelve [(título, link de compra)] de la cartelera IMAX."""
    inicio = html.find(BLOQUE_IMAX)
    if inicio == -1:
        raise FormatoCambiado("No encontré la cartelera IMAX en la página.")
    fin = html.find('id="cartelera_', inicio + len(BLOQUE_IMAX))
    bloque = html[inicio:fin if fin != -1 else None]

    peliculas = []
    for caja in bloque.split('class="boxfilm')[1:]:
        afiche = re.search(r'class="afiche-pelicula".*?href="([^"]+)"', caja, re.S)
        titulo = re.search(r'class="titulo-pelicula".*?<a[^>]*>(.*?)</a>', caja, re.S)
        if afiche and titulo:
            peliculas.append((" ".join(titulo.group(1).split()), afiche.group(1)))
    if not peliculas:
        raise FormatoCambiado("La cartelera IMAX está vacía o cambió de formato.")
    return peliculas


def es_dune(titulo):
    sin_tildes = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return re.search(r"\bdun[ae]\b", sin_tildes.lower()) is not None


def notificar(topic, titulo, mensaje, prioridad="default", link=None, etiquetas=""):
    encabezados = {"Title": titulo, "Priority": prioridad, "Tags": etiquetas}
    if link:
        encabezados["Click"] = link
        encabezados["Actions"] = f"view, Comprar entradas, {link}"
    pedido = urllib.request.Request(
        NTFY_URL + topic, data=mensaje.encode("utf-8"), headers=encabezados, method="POST"
    )
    with urllib.request.urlopen(pedido, timeout=30):
        pass


def marcar_encontrado():
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a", encoding="utf-8") as archivo:
            archivo.write("encontrado=true\n")


def main():
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        sys.exit("Falta la variable NTFY_TOPIC.")
    prueba = "--prueba" in sys.argv[1:]

    peliculas = peliculas_imax(descargar(CARTELERA_URL))
    print("En IMAX hoy:", "; ".join(titulo for titulo, _ in peliculas))

    dune = [(titulo, link) for titulo, link in peliculas if es_dune(titulo)]
    if dune:
        titulo, link = dune[0]
        notificar(
            topic,
            "¡Salieron las entradas de Dune 3 en IMAX!",
            f"\"{titulo}\" ya está a la venta en IMAX Norcenter. Tocá para comprar.",
            prioridad="urgent",
            link=link,
            etiquetas="rotating_light,film_projector",
        )
        marcar_encontrado()
        print(f"Encontrado: {titulo} -> {link}")
    elif prueba:
        notificar(
            topic,
            "Prueba del aviso de Dune 3",
            "El notificador funciona. Hoy en IMAX: "
            + ", ".join(titulo for titulo, _ in peliculas),
            etiquetas="white_check_mark",
        )


if __name__ == "__main__":
    main()
