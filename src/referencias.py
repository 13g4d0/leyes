"""Reglas de extracción de citas y modificaciones en normas dominicanas.

Todo opera sobre texto "plegado" (minúsculas, sin tildes). Ver README para las decisiones.
"""
import re
import unicodedata
from collections import Counter

MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre setiembre "
         "octubre noviembre diciembre").split()
_MES = "|".join(MESES)


ORD = "primer segund tercer cuart quint sext septim octav noven decim".split()
RE_ORD = re.compile(r"\b(articulo\s+)((?:%s)o)\b" % "|".join(ORD))


def plegar(t):
    t = re.sub(r"\n\s*[-_—–]{1,2}\s*\d{1,4}\s*[-_—–]{1,2}\s*(?=\n)", "\n", t)              # número de página
    t = re.sub(r"(?<=[a-záéíóúñ])[-¬]\s*\n+\s*(?=[a-záéíóúñ])", "", t)   # guion de fin de línea
    t = "".join(unicodedata.normalize("NFKD", c)[:1] if c not in "“”«»" else '"' for c in t)
    t = re.sub(r"[‐‑‒–—―]", "-", t)
    t = re.sub(r"\s+", " ", t).lower()
    # letras sueltas que deja el PDF: "a rticulo", "la le y no. 3489", "de c reto"
    t = re.sub(r"\ba ?r ?t ?i ?c ?u ?l ?o( ?s)?\b", lambda m: "articulo" + ("s" if m[1] else ""), t)
    t = re.sub(r"\b(?:l ey|le y)(es)?\b", lambda m: "ley" + (m[1] or ""), t)
    t = re.sub(r"\ble yes\b|\bl eyes\b|\bley es(?= n)", "leyes", t)
    return RE_ORD.sub(lambda m: m.group(1) + str(ORD.index(m.group(2)[:-1]) + 1), t)


# --- menciones a leyes -------------------------------------------------------
_NUM_PRE = r"(?:i?n(?:umeros?|ums?|ros?|\.?\s?os?|[9evy])?[\s.,:;?*'\"-]{0,4})"
_NUM = r"(\d{1,2}[.,]\d{3}(?!\d)|\d{1,5}(?:\s\d(?=\s?-\s?\d{2}))?)(?:\s?-\s?((?:19|20)\d{2}|\d{2}))?(?![\d])"
RE_LEY = re.compile(r"\b(ley(?:es)?)\s+(?:(?:organica|general|sectorial)\s+)?" + _NUM_PRE + "?" + _NUM + r"(?:\s?-?\s?bis\b)?")
# "la ley 118 de telecomunicaciones, de fecha 1 de febrero de 1966": el nombre va entre el número y la fecha
RE_FECHA_LEJOS = re.compile(r"[\s,]+(?:(?!\bley|\bart|\bdecreto|\bmodific|\bderog)[^.;:\"\d]){3,90}?,?\s+(?:de\s+fecha|del?)\s+\d{1,2}\s+de\s+(?:%s)\s+"
                            r"(?:del?\s+)?(?:ano\s+)?((?:18|19|20)\d{2})\b" % _MES)
# "Ley de Vías de Comunicación, N° 1474": nombre entre la palabra ley y el número
RE_LEY_NOMBRE = re.compile(r"\b(ley)\s+(?!n)(?:(?!\bley|\bart|\bdecreto|\bresoluci|\bgaceta|\bg\.\s?o|\bpor\b)[^.;:\"\d]){4,180}?"
                           r"\b(?:n(?:umero|um|o|ro)|n(?=[?*'.°]))[\s.,:;?*'°o]{0,4}" + _NUM)
RE_SIG = re.compile(r"\s*(?:,|;|y|e)\s*(?:y\s+)?(?:la\s+)?(" + _NUM_PRE + ")?" + _NUM)
RE_FECHA = re.compile(
    r"[\s,.]*(?:de\s+fecha|del?|d/f\.?)\s+(?:(?:dia\s+)?[\w()]+(?:\s*\(\d+\))?\s*(?:del?\s+)?(?:mes\s+de\s+)?(?:%s)"
    r"\s*,?\s*(?:del?\s+)?)?(?:ano\s+)?((?:18|19|20)\d{2})\b" % _MES)
RE_CODIGO = re.compile(
    r"\bcodigo\s+(tributario|procesal\s+penal|penal|civil|de\s+trabajo|laboral|de\s+comercio|"
    r"de\s+procedimiento\s+civil|de\s+procedimiento\s+criminal)\b")
RE_PROPIA = re.compile(r"\b(?:la\s+presente|esta(?:\s+misma)?)\s+ley\b")


def siglo(yy, ano_fuente):
    return 2000 + yy if 2000 + yy <= ano_fuente else 1900 + yy


def id_codigo(nombre, fecha):
    n = re.sub(r"\s+", " ", nombre)
    if n == "tributario":
        return "ley-11-1992" if fecha >= "1992" else None
    if n == "procesal penal":
        return "ley-97-2025" if fecha >= "2025-12-10" else "ley-76-2002" if fecha >= "2002" else None
    if n in ("de trabajo", "laboral"):
        return "ley-16-1992" if fecha >= "1992-05-29" else "codigo-trabajo-1951"
    if n == "penal":
        return "ley-74-2025" if fecha >= "2025-08-03" else "codigo-penal-1884"
    return "codigo-" + n.replace("de ", "").replace(" ", "-")


class Resolutor:
    """Convierte (número, sufijo, año de la fecha citada) en un id canónico ley-<n>-<aaaa>."""

    def __init__(self, ids_corpus):
        self.corpus = set(ids_corpus)
        self.por_num = {}
        self.dudosas = Counter()
        self.guion = Counter()        # (número, año) vistos escritos con guion

    def aprender(self, num, ano):
        self.por_num.setdefault(num, Counter())[ano] += 1

    def __call__(self, num, suf, ano_cita, ano_fuente):
        num = re.sub(r"[\s.,]", "", num)
        if suf:
            y = int(suf) if len(suf) == 4 else siglo(int(suf), ano_fuente)
            return self._id(int(num), y, exacto=True)
        # "17607, del 17 de julio de 2007" = 176-07: la extracción del PDF perdió el guion
        if ano_cita and ano_cita >= 1985 and len(num) >= 3 and num.endswith("%02d" % (ano_cita % 100)):
            return self._id(int(num[:-2]), ano_cita, exacto=True)
        # la numeración corrida nunca pasó de ~6300: un número mayor es otro guion perdido
        if not ano_cita and int(num) > 6300 and ano_fuente >= 1985:
            return self._id(int(num[:-2]), siglo(int(num[-2:]), ano_fuente), exacto=True)
        if ano_cita:
            return self._id(int(num), ano_cita, exacto=False)
        if len(num) >= 3 and ano_fuente >= 1985:     # "Ley No.1192, del Código Tributario" = 11-92
            y = siglo(int(num[-2:]), ano_fuente)
            if self.guion[int(num[:-2]), y] > 3 * sum(self.por_num.get(int(num), {}).values()):
                return self._id(int(num[:-2]), y, exacto=True)
        c = Counter({a: k for a, k in self.por_num.get(int(num), {}).items() if a <= ano_fuente})
        if c:
            return self._id(int(num), c.most_common(1)[0][0], exacto=False)
        self.dudosas[int(num)] += 1
        return f"ley-{int(num)}-s.f."

    def _id(self, n, y, exacto):
        i = f"ley-{n}-{y}"
        if not exacto and i not in self.corpus:       # promulgada en diciembre, publicada en enero
            for d in (1, -1):
                if f"ley-{n}-{y+d}" in self.corpus:
                    return f"ley-{n}-{y+d}"
        return i


def crudas(t):
    """Menciones crudas: (ini, fin, num, sufijo, año citado)."""
    out = []
    directas = list(RE_LEY.finditer(t))
    vistos = {m.start() for m in directas}
    for m in directas + [m for m in RE_LEY_NOMBRE.finditer(t) if m.start() not in vistos]:
        fin, plural = m.end(), m.group(1) == "leyes"
        num, suf = m.group(2), m.group(3)
        ini = m.start()
        while True:
            f = RE_FECHA.match(t, fin) or (None if suf else RE_FECHA_LEJOS.match(t, fin))
            ano = int(f.group(1)) if f else None
            if f:
                fin = f.end()
            out.append((ini, fin, num, suf, ano))
            if not plural:
                break
            s = RE_SIG.match(t, fin)
            if not s or not (s.group(1) or s.group(3)):
                break
            ini, fin, num, suf = s.start(), s.end(), s.group(2), s.group(3)
    return sorted(out, key=lambda x: x[:2])


def menciones(t, fecha, resolver):
    """Lista ordenada de (ini, fin, id) de leyes y códigos citados."""
    ano = int(fecha[:4])
    cs = crudas(t)
    # "la Ley núm. 137-11 ... la referida Ley 137": sin año, vale el que el mismo texto le da a ese número
    aqui = {}
    for _, _, n, s, _ in cs:
        if s:
            aqui.setdefault(n, Counter())[s] += 1
    out = [(a, b, resolver(n, s if s or y or n not in aqui else aqui[n].most_common(1)[0][0], y, ano)) for a, b, n, s, y in cs]
    for m in RE_CODIGO.finditer(t):
        i = id_codigo(m.group(1), fecha)
        # fórmula de entrada en vigor ("transcurridos los plazos fijados en el Código Civil"): no es una cita
        if i and not (m.group(1) == "civil" and "plazo" in t[max(0, m.start() - 110):m.start()]):
            out.append((m.start(), m.end(), i))
    return sorted(out)


# --- modificaciones ----------------------------------------------------------
VERBOS = {
    "deroga": r"se\s+(?:derogan?|abrogan?|suprimen?|eliminan?)|der[o]g(?:uese|anse|ase)|"
              r"quedan?\s+(?:\w+\s+){0,2}(?:derogad|abrogad|suprimid)[oa]s?|(?:presente|esta)\s+ley\s+(?:deroga|abroga)|"
              r"(?:se\s+dejan?|quedan?)\s+sin\s+(?:ningun\s+)?efecto",
    "agrega": r"se\s+(?:agregan?|adicionan?|anaden?|incorporan?|insertan?)|agreg(?:uese|ase)",
    "modifica": r"se\s+(?:modifican?|enmiendan?|reforman?|sustituyen?|reemplazan?)|modifi(?:quese|case|canse|quense)|"
                r"quedan?\s+(?:\w+\s+){0,2}(?:modificad|reformad|sustituid|enmendad)[oa]s?",
}
RE_VERBO = re.compile("|".join(f"(?P<{k}>\\b(?:{v}))" for k, v in VERBOS.items()))
RE_FIN = re.compile(r"\bpara\s+que\b|\ba\s+(?:los\s+)?fin(?:es)?\s+de\s+que\b|\bpara\s+(?:que\s+)?en\s+lo\s+adelante\b|"
                    r"\bcuy[oa]s?\s+textos?\b|:|\"|(?<!\bart)(?<!\barts)(?<!\bno)(?<!\bnum)(?<!\bnos)(?<!\bn)\.\s")
RE_HIST = re.compile(r"\b(?:modificad|reformad|enmendad|agregad)[oa]s?\s+(?:\w+\s+){0,3}(?:por|mediante)\b")
_ART = r"\d{1,4}(?:[.-]\d{1,2}(?!\d))?(?:\s?[.-]?\s?(?:bis|ter|quater)\b)?"
RE_ART = re.compile(rf"\barts?(?:iculos?)?[\s.,:]*(?:nos?\.?\s*)?({_ART}(?:\s*(?:,|y|e|al|a|hasta)\s*(?:y\s+)?"
                    rf"(?:(?:el|los|del)\s+)?(?:arts?(?:iculos?)?[\s.]*)?{_ART})*)")
RE_PARCIAL = re.compile(r"\b(?:parrafos?|literal(?:es)?|numeral(?:es)?|acapites?|incisos?|ordinal(?:es)?|apartados?|"
                        r"parte\s+capital|letras?|parte\s+final|aplicacion)\b")
RE_SECCION = re.compile(r"\b(?:capitulos?|titulos?|seccion(?:es)?|disposicion(?:es)?|parrafos?|parte)\b")


def articulos(t):
    out = []
    for m in RE_ART.finditer(t):
        toks = re.findall(rf"{_ART}|\bal?\b|\bhasta\b", m.group(1))
        prev = rango = None
        for k in toks:
            if k in ("a", "al", "hasta"):
                rango = prev
                continue
            k = re.sub(r"\s", "", re.sub(r"\s?[.-]?\s?(?=bis|ter|quater)", "", k))
            if rango and k.isdigit() and rango.isdigit() and 0 < int(k) - int(rango) <= 400:
                out += [str(i) for i in range(int(rango) + 1, int(k))]
            out.append(k)
            prev, rango = k, None
    return list(dict.fromkeys(out))


def grupos(zona):
    """[(artículos, parcial)] por grupo: 'los artículos 288 y 315, así como el literal o) del artículo 214'."""
    ms = list(RE_ART.finditer(zona))
    if not ms:
        return []
    parc = [False] * len(ms)
    cortes = [0] + [m.end() for m in ms]
    for i in range(len(ms) + 1):
        hueco = zona[cortes[i]:ms[i].start() if i < len(ms) else len(zona)]
        if not RE_PARCIAL.search(hueco):
            continue
        siguiente = i < len(ms) and (i == 0 or re.search(r"\b(?:del|al|de los|a los|en el)\s+$", hueco))
        parc[i if siguiente else i - 1] = True
    return [(articulos(m.group()), p, bool(re.search(r"\b(?:al?|del|en el|a los|de los)\s+$", zona[:m.start()])))
            for m, p in zip(ms, parc)]


def _eventos(tipo, seg, ini_ley, fin_ley, destino, evid):
    antes, despues = seg[:ini_ley], seg[fin_ley:]
    if re.search(r"\b(?:reglamento|decreto|resolucion)\b(?!.*\bart)", antes):
        return []                       # el objeto es un reglamento, la ley solo se menciona
    # "se eliminan las exenciones previstas en los artículos 10 y 23": cambia el artículo, no lo deroga
    if tipo == "deroga" and re.match(r"(?:se|quedan?)\s+(?:elimin|suprim)\w+(?!\s+(?:el|los)\s+art)", antes + " "):
        tipo = "modifica"
        antes = antes.replace("art", "literal art", 1) if RE_ART.search(antes) else antes
    gs, zona = grupos(antes), antes
    if not gs:
        resto = re.split(r"\bque\b|\bpor\b|\bmediante\b|\bexcep|\bsalvo\b|" + RE_HIST.pattern, despues)[0]
        resto = re.sub(RE_ART.pattern + r"\s+(?:del|de la)\s+(?:codigo|ley)\b", " ", resto)   # de otra norma
        gs, zona = grupos(resto), antes + " " + resto
    if not gs:
        parcial = bool(RE_PARCIAL.search(zona))
        contraria = re.match(r"[^,;]{0,60}?\ben\s+(?:todo\s+|todas?\s+)?(?:lo|cuanto|las\s+partes)\b", despues)
        contraria = contraria or re.search(r"\b(?:excep\w+|salvo)\b.{0,30}\bart", despues)
        total = tipo == "deroga" and not RE_SECCION.search(antes) and not parcial and not contraria \
            and not re.search(r"\barts?\b|\barticulos?\b", antes)
        tipo = "modifica" if tipo != "deroga" or parcial else tipo
        return [dict(tipo=tipo, destino=destino, articulos=[], parcial=parcial, ley_completa=total, evidencia=evid.strip())]
    out = []
    for arts, parcial, dentro in gs:
        tp, pa = tipo, parcial
        if tipo == "agrega":            # ¿artículo nuevo, o texto nuevo en un artículo existente?
            nuevo = not parcial and not dentro
            tp, pa = ("agrega_articulo", False) if nuevo else ("modifica", True)
        if tipo == "deroga" and parcial:
            tp = "modifica"             # se deroga un párrafo: el artículo sigue vivo, modificado
        out.append(dict(tipo=tp, destino=destino, articulos=arts, parcial=pa, ley_completa=False, evidencia=evid.strip()))
    return out


def modificaciones(t, fecha, resolver, propio, destino_titulo=None):
    """Eventos que el texto operativo `t` (un artículo de la norma `propio`) produce sobre otras leyes."""
    evs, verbos = [], list(RE_VERBO.finditer(t))
    for j, v in enumerate(verbos):
        tipo = v.lastgroup
        tope = min(len(t), v.end() + 1500)
        f = RE_FIN.search(t, v.end(), tope)
        fin = f.start() if f else tope
        # lista de derogaciones: "se derogan las siguientes disposiciones: 1) ...; 2) ..."
        lista = tipo == "deroga" and f and f.group() == ":"
        if lista:
            fin = min(len(t), v.end() + 5000)
            if j + 1 < len(verbos):
                fin = min(fin, verbos[j + 1].start())
        cl = t[v.start():fin]
        segs = [cl] if not lista else re.split(r";|(?<=[\s:])(?:\d{1,2}|[a-z])[).]\s*-?\s|(?<=\d{4})\.\s", cl)
        if lista:       # la ley puede ir solo al final ("art. 1; art. 3 de la Ley X") o solo en el encabezado
            juntos, pend, cabeza = [], "", t[v.start():f.start()]
            for s in segs:
                pend = (pend + "; " + s) if pend else s
                if menciones(s, fecha, resolver):
                    juntos.append(pend); pend = ""
            mc = menciones(cabeza, fecha, resolver)
            if mc:
                evs.extend(_eventos(tipo, cl, len(cl), len(cl), mc[0][2], cl[:260]))
                continue
            segs = juntos + ([pend] if pend else [])
        for s in segs:
            ms = menciones(s, fecha, resolver)
            pr = RE_PROPIA.search(s, v.end() - v.start() if s is cl else 0)
            if not ms:
                if not pr and destino_titulo and articulos(s) and not lista:
                    evs.extend(_eventos(tipo, s, len(s), len(s), destino_titulo, s[:260]))
                continue
            if pr and pr.start() < ms[0][0]:
                continue
            # "...artículo 825 del mismo código, reformado por la ley 1757": la 1757 no es el destino
            if RE_HIST.search(s[:ms[0][0]][-60:]) and not re.search(r"\bquedan?\b", s[:ms[0][0]][-60:]):
                continue
            a, b, d = ms[0]
            base = s[:a]
            evs.extend(_eventos(tipo, s, a, b, d, s[:260]))
            ant = b
            for a2, b2, d2 in ms[1:]:
                enlace = s[ant:a2]
                if re.fullmatch(r"\s*(?:,|;|y|e|y\s+de|asi\s+como)*\s*(?:de\s+)?(?:las?\s+)?", enlace) or (
                        tipo == "deroga" and re.search(r"(?:,|;|\by|\be|asi como)\s+(?:de\s+)?(?:las?\s+)$", enlace)
                        and not RE_HIST.search(enlace)):
                    if d2 != d:
                        evs.extend(_eventos(tipo, s[ant:], a2 - ant, b2 - ant, d2, s[:260]))
                    ant = b2
                else:
                    break
    vistos, out = set(), []
    for e in evs:
        k = (e["tipo"], e["destino"], tuple(e["articulos"]), e["parcial"])
        if e["destino"] != propio and k not in vistos:
            vistos.add(k)
            out.append(e)
    return out


def historial(t, fecha, resolver):
    """'Ley A..., modificada por la Ley B' -> (B, A). Sirve para medir la cobertura del corpus."""
    out, ms = [], menciones(t, fecha, resolver)
    for h in RE_HIST.finditer(t):
        a = [m for m in ms if m[1] <= h.start() and h.start() - m[1] < 220]
        b = [m for m in ms if 0 <= m[0] - h.end() < 60]
        if a and b and a[-1][2] != b[0][2]:
            out.append((b[0][2], a[-1][2]))
    return out
