import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from aviso import FormatoCambiado, es_dune, peliculas_imax  # noqa: E402

CARTELERA = (pathlib.Path(__file__).parent / "cartelera_sin_dune.html").read_text(
    encoding="utf-8", errors="replace"
)

CAJA_DUNE = """
    <div class="boxfilm col-lg-3 col-md-3 col-sm-4 col-xs-6 ">
        <div class="afiche-pelicula" >
            <a href="https://entradas.todoshowcase.com/showcase/pelicula?filmid=9999&house_id=3250" target="_blank">
                <img src="x.jpg">
            </a>
        </div>
        <div class="titulo-pelicula">
            <h2><a href="https://entradas.todoshowcase.com/showcase/pelicula?filmid=9999" target="_blank">
                Dune: Parte Tres							</a></h2>
        </div>
    </div>
"""


class PeliculasImax(unittest.TestCase):
    def test_lee_la_cartelera_imax_real(self):
        titulos = [titulo for titulo, _ in peliculas_imax(CARTELERA)]
        self.assertIn("Godzilla Minus Zero", titulos)
        self.assertIn("La Odisea", titulos)
        self.assertFalse(any(es_dune(titulo) for titulo in titulos))

    def test_el_link_es_el_de_la_sala_imax(self):
        for _, link in peliculas_imax(CARTELERA):
            self.assertIn("house_id=3250", link)

    def test_encuentra_dune_cuando_aparece_en_imax(self):
        html = CARTELERA.replace(
            'id="cartelera_cine_40219" class="div-cartelera ">',
            'id="cartelera_cine_40219" class="div-cartelera ">' + CAJA_DUNE,
        )
        dune = [(t, l) for t, l in peliculas_imax(html) if es_dune(t)]
        self.assertEqual(dune[0][0], "Dune: Parte Tres")
        self.assertTrue(dune[0][1].endswith("filmid=9999&house_id=3250"))

    def test_ignora_dune_en_otras_salas(self):
        html = CARTELERA.replace(
            'id="cartelera_anticipada"', 'id="cartelera_anticipada">' + CAJA_DUNE + "<div "
        )
        self.assertFalse(any(es_dune(t) for t, _ in peliculas_imax(html)))

    def test_falla_si_cambia_el_formato(self):
        with self.assertRaises(FormatoCambiado):
            peliculas_imax("<html>Showcase renovado</html>")


class EsDune(unittest.TestCase):
    def test_variantes_del_titulo(self):
        for titulo in ["Dune: Parte Tres", "DUNE: PART THREE", "Duna: Parte 3", "Dune 3 (IMAX)"]:
            self.assertTrue(es_dune(titulo), titulo)

    def test_no_confunde_otras_palabras(self):
        for titulo in ["Dunes", "Fortuna", "Duncan", "La Odisea"]:
            self.assertFalse(es_dune(titulo), titulo)


if __name__ == "__main__":
    unittest.main()
