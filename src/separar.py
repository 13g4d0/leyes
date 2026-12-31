"""Separa las normas que un archivo de LawCodex trae pegadas (el tomo anual se cortó de menos).

Una norma nueva empieza en su encabezado ("Ley No. 361-98 que concede..."), que se reconoce por ir tras la firma del
presidente o por repetirse después de la fórmula "EL CONGRESO NACIONAL En Nombre de la República Ley No. 361-98"."""
import re

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
_CAP = r"(Ley|Res(?:oluci[óo]n)?|Dec(?:reto)?)\.?\s*(?:N\s?[oº°]|N[úu]m)\s?\.?\s*(\d{1,4})\s*[-–]\s*(\d{2})\b"
_PRES = r"(?:Leonel\s+Fern[áa]ndez(?:\s+Reyna)?|Hip[óo]lito\s+Mej[íi]a(?:\s+Dom[íi]nguez)?|Danilo\s+Medina|Luis\s+(?:Rodolfo\s+)?Abinader(?:\s+Corona)?|Joaqu[íi]n\s+Balaguer)"
RE_TRAS_FIRMA = re.compile(_PRES + r"[\s*_.]{1,8}(?=" + _CAP + ")", re.I)
RE_FORMULA = re.compile(r"EL\s+CONGRESO\s+NACIONAL\W{1,8}En\s+Nombre\s+de\s+la\s+Rep[úu]blica(?:[\s*_.]{1,8}" + _CAP + ")?", re.I)
RE_CAP = re.compile(_CAP, re.I)
TIPO = {"l": "ley", "r": "resolucion", "d": "decreto"}


def segmentos(t):
    """[(tipo, num, año, texto)]; el primero, que es el propio del archivo, va con (None, None, None, texto)."""
    cortes = {}
    for m in RE_TRAS_FIRMA.finditer(t):
        cortes[m.end()] = (TIPO[m[1][0].lower()], int(m[2]), int(m[3]))
    formulas = list(RE_FORMULA.finditer(t))
    for m in formulas:
        if not m[1]:
            continue
        clave = (TIPO[m[1][0].lower()], int(m[2]), int(m[3]))
        if clave in cortes.values():
            continue
        desde = max(0, m.start() - 1500)
        prev = [c for c in RE_CAP.finditer(t, desde, m.start()) if (TIPO[c[1][0].lower()], int(c[2]), int(c[3])) == clave]
        cortes[prev[0].start() if prev else m.start()] = clave
    puntos = sorted(p for p in cortes if p > 200)
    out = [(None, None, None, t[:puntos[0]] if puntos else t)]
    for a, b in zip(puntos, puntos[1:] + [len(t)]):
        k, n, y = cortes[a]
        out.append((k, n, y + (2000 if y <= 26 else 1900), t[a:b]))
    return out


RE_DIA = re.compile(r"\(\s*(\d{1,2})\s*\)?\s*d[íi]as?\s*,?\s*del\s+mes\s+de\s+([a-z]+)", re.I)
RE_GO = re.compile(r"G\.\s?O\.\s?N[oº°]\.?\s*\d+\s*,?\s*del?\s+(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)\s+(\d{4})", re.I)


def fecha(seg, ano):
    """Promulgación: la última '(16) días del mes de mayo' del texto; si no hay, la de la Gaceta del encabezado."""
    v = [(int(d), m.lower()) for d, m in RE_DIA.findall(seg) if m.lower() in MESES and 1 <= int(d) <= 31]
    if v:
        return f"{ano}-{MESES.index(v[-1][1]) + 1:02d}-{min(v[-1][0], 28 if v[-1][1] == 'febrero' else 30 if v[-1][1] in ('abril', 'junio', 'septiembre', 'noviembre') else 31):02d}"
    g = RE_GO.search(seg[:1500])
    if g and g[2].lower() in MESES:
        return f"{g[3]}-{MESES.index(g[2].lower()) + 1:02d}-{int(g[1]):02d}"


_ORD = ["primer", "segund", "tercer", "cuart", "quint", "sext", "s[eé]ptim", "octav", "noven", "d[eé]cim"]
RE_ARTICULO = re.compile(r"(?<![\w“\"«])(?<![“\"«] )(?:art[íi]culo|art\.?)[\s*_.]{0,4}(?:(\d{1,3})(?!\d|\s*,|\s+(?:de|del|y|al?)\s)|("
                         + "|".join(f"{o}o?" for o in _ORD) + r")\b(?!\s+(?:de|del|y|al?)\s)|([úu]nico)\b)", re.I)


def partir(t):
    """Texto corrido -> {'preambulo': ..., 'articulo-001': ...}, siguiendo la numeración propia (1, 2, 3...).

    Los artículos que la ley cita entre comillas rompen la secuencia o llevan comilla delante, y no cortan."""
    cortes, espera = [], 1
    for m in RE_ARTICULO.finditer(t):
        n = int(m[1]) if m[1] else 1 if m[3] else next(i for i, o in enumerate(_ORD, 1) if re.match(o, m[2], re.I))
        if espera <= n <= espera + (2 if cortes else 0):      # tolera uno o dos encabezados ilegibles
            cortes.append((m.start(), n)); espera = n + 1
    if not cortes:                  # sin artículos reconocibles: lo operativo va tras la fórmula de promulgación
        q = re.split(r"(?i)ha\s+dado\s+la\s+siguiente\s+ley\s*:?", t, maxsplit=1)
        return {"preambulo": q[0], "texto": q[1]} if len(q) == 2 else {"preambulo": t}
    out = {"preambulo": t[:cortes[0][0]]}
    for (a, n), (b, _) in zip(cortes, cortes[1:] + [(len(t), 0)]):
        out[f"articulo-{n:03d}"] = t[a:b]
    return out
