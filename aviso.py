"""Avisa al celular (vía ntfy) cuando una película de Dune (Parte 1, 2 o 3) aparece
en la cartelera del IMAX Theatre de Showcase Norcenter.

Cada parte se avisa una sola vez: las ya avisadas quedan en avisados.json, que el
workflow guarda en el repo.

Uso:
    python aviso.py            # revisa y avisa solo si aparece una parte nueva
    python aviso.py --prueba   # además manda un aviso con lo que hay hoy en IMAX

Variables de entorno:
    NTFY_TOPIC      canal de ntfy al que se suscribe el celular (obligatoria)
    GITHUB_OUTPUT   la pone GitHub Actions; ahí se escriben nuevos=true y completo=true
"""

import json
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
AVISADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avisados.json")
# Cuando las tres estén avisadas, el chequeo se apaga solo.
PARTES = ("parte 1", "parte 2", "parte 3")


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


def _normalizar(titulo):
    sin_tildes = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return sin_tildes.lower()


def es_dune(titulo):
    return re.search(r"\bdun[ae]\b", _normalizar(titulo)) is not None


def parte_de_dune(titulo):
    """Qué Dune es: "parte 1", "parte 2", "parte 3", "maratón", o None si no es Dune.

    Un "Dune" a secas (o "Duna") es la primera película.
    """
    if not es_dune(titulo):
        return None
    texto = _normalizar(titulo)
    if re.search(r"maraton|trilogia|saga|doble", texto):
        return "maratón"
    partes = set()
    if re.search(r"\b(3|iii|tres|three)\b", texto):
        partes.add("parte 3")
    if re.search(r"\b(2|ii|dos|two)\b", texto):
        partes.add("parte 2")
    if re.search(r"\b(1|i|uno|one)\b", texto):
        partes.add("parte 1")
    if len(partes) > 1:
        return "maratón"
    return partes.pop() if partes else "parte 1"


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


def leer_avisados():
    try:
        with open(AVISADOS, encoding="utf-8") as archivo:
            return set(json.load(archivo))
    except FileNotFoundError:
        return set()


def guardar_avisados(avisados):
    with open(AVISADOS, "w", encoding="utf-8") as archivo:
        json.dump(sorted(avisados), archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


def salida_github(**valores):
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a", encoding="utf-8") as archivo:
            for clave, valor in valores.items():
                archivo.write(f"{clave}={str(valor).lower()}\n")


def dunes_nuevos(peliculas, avisados):
    """[(parte, título, link)] de las partes de Dune en IMAX que todavía no se avisaron."""
    nuevos = {}
    for titulo, link in peliculas:
        parte = parte_de_dune(titulo)
        if parte and parte not in avisados and parte not in nuevos:
            nuevos[parte] = (parte, titulo, link)
    return list(nuevos.values())


def main():
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        sys.exit("Falta la variable NTFY_TOPIC.")
    prueba = "--prueba" in sys.argv[1:]

    peliculas = peliculas_imax(descargar(CARTELERA_URL))
    print("En IMAX hoy:", "; ".join(titulo for titulo, _ in peliculas))

    avisados = leer_avisados()
    nuevos = dunes_nuevos(peliculas, avisados)
    for parte, titulo, link in nuevos:
        notificar(
            topic,
            # En el título solo va la parte (texto conocido): el header HTTP no acepta
            # cualquier carácter. El nombre exacto de Showcase va en el mensaje.
            f"¡Salieron las entradas de Dune ({parte}) en IMAX!",
            f"\"{titulo}\" ya está a la venta en IMAX Norcenter. Tocá para comprar.",
            prioridad="urgent",
            link=link,
            etiquetas="rotating_light,film_projector",
        )
        avisados.add(parte)
        print(f"Encontrado ({parte}): {titulo} -> {link}")

    if nuevos:
        guardar_avisados(avisados)
    salida_github(nuevos=bool(nuevos), completo=all(p in avisados for p in PARTES))

    if prueba:
        notificar(
            topic,
            "Prueba del aviso de Dune en IMAX",
            "El notificador funciona. Hoy en IMAX: "
            + ", ".join(titulo for titulo, _ in peliculas)
            + ". Ya avisados: "
            + (", ".join(sorted(avisados)) or "ninguno"),
            etiquetas="white_check_mark",
        )


if __name__ == "__main__":
    main()
