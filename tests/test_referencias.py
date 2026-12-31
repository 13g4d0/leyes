"""Casos reales tomados del corpus."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import referencias as R

res = R.Resolutor(["ley-5220-1960", "ley-189-2011"])
res.guion[11, 1992] = 50


def ev(txt, fecha="2020-01-01", propio="ley-0-2020"):
    return [(e["tipo"], e["destino"], e["articulos"], e["parcial"], e["ley_completa"])
            for e in R.modificaciones(R.plegar(txt), fecha, res, propio)]


@pytest.mark.parametrize("txt,ids", [
    ("Ley núm.17607, del 17 de julio de 2007", ["ley-176-2007"]),
    ("Ley No.7 6 -02, que establece", ["ley-76-2002"]),
    ("Ley No. 2569, del 4 de diciembre de 1950", ["ley-2569-1950"]),
    ("Ley No. 5220, del 21 de septiembre de 1959", ["ley-5220-1960"]),
    ("Ley No.1192, del Código Tributario", ["ley-11-1992", "ley-11-1992"]),
    ("las leyes núm. 99-25 y núm. 43-26", ["ley-99-2025", "ley-43-2026"]),
    ("Ley de Vias de Comunicación, N° 1474, del 22 de febrero de 1938", ["ley-1474-1938"]),
    ("Ley No. 50-87", ["ley-50-1987"]),
    ("una vez transcurridos los plazos fijados en el Código Civil Dominicano", []),
    ("los artículos 2044 y siguientes del Código Civil", ["codigo-civil"]),
])
def test_menciones(txt, ids):
    assert [m[2] for m in R.menciones(R.plegar(txt), "2026-12-03", res)] == ids


@pytest.mark.parametrize("txt,esperado", [
    ("Se modifica el artículo 31 de la Ley núm.76-02, modificada por la Ley núm.10-15, para que diga:",
     [("modifica", "ley-76-2002", ["31"], False, False)]),
    ("Se deroga el literal e) del Artículo 316 del Código Tributario.",
     [("modifica", "ley-11-1992", ["316"], True, False)]),
    ("Quedan derogados los artículos 288 y 315, así como el literal o), del artículo 214, de la Ley núm.491-06.",
     [("deroga", "ley-491-2006", ["288", "315"], False, False), ("modifica", "ley-491-2006", ["214"], True, False)]),
    ("Se agrega el artículo 9.1 a la Ley No.37-17, que", [("agrega_articulo", "ley-37-2017", ["9.1"], False, False)]),
    ("Se agrega un numeral 11 al artículo 10 de la Ley núm. 589-16", [("modifica", "ley-589-2016", ["10"], True, False)]),
    ("Se derogan: El Párrafo VIII del Artículo 116; los artículos 121 y 125; también los párrafos I y II del Artículo 127 "
     "de la Ley General de las Sociedades, No.479-08.",
     [("modifica", "ley-479-2008", ["116"], True, False), ("deroga", "ley-479-2008", ["121", "125"], False, False),
      ("modifica", "ley-479-2008", ["127"], True, False)]),
    ("Se deroga la Ley No.673, del 19 de julio de 1982, que modifica los artículos 204 y 205 de la Ley No.6186, de 1963.",
     [("deroga", "ley-673-1982", [], False, True)]),
    ("La presente ley deroga las leyes siguientes: 1) La Ley núm.64, del 19 de noviembre de 1924; "
     "2) Los artículos: 400 y 403 de la Ley núm.136-03, del 7 de agosto de 2003.",
     [("deroga", "ley-64-1924", [], False, True), ("deroga", "ley-136-2003", ["400", "403"], False, False)]),
    ("La presente ley deroga y sustituye la Ley núm. 72-02, sobre Lavado de Activos, con excepción de los artículos 14 y 33.",
     [("deroga", "ley-72-2002", [], False, False)]),
    ("Se modifica el artículo 5 de la presente ley conforme a la Ley No. 1-12.", []),
    ("Se derogan los artículos 91 al 93 del Código de Comercio", [("deroga", "codigo-comercio", ["91", "92", "93"], False, False)]),
])
def test_modificaciones(txt, esperado):
    assert ev(txt) == esperado
