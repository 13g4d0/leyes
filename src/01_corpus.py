"""Fuentes clonadas (ver bajar.sh) -> datos/normas.csv, datos/textos.jsonl y datos/textos_alt.jsonl

Si una norma está en varias fuentes manda la primera: lexifina, LawCodex, ley.do, PDF. Las copias de LawCodex de leyes
que ya están en lexifina van a textos_alt.jsonl: sirven para validar el extractor, no para el análisis."""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path
import pandas as pd
from separar import MESES, fecha as fecha_de, partir, segmentos

SRC, OUT = Path(sys.argv[1]), Path(__file__).parents[1] / "datos"
REPO = SRC / "lexifina"
FMT = "%x1e%s%x1f%b%x1f%(trailers:key=In-force,valueonly,separator=)%x1f%(trailers:key=Text-source,valueonly,separator=)%x1f"
log = subprocess.run(["git", "-C", REPO, "log", "--reverse", "--no-renames", "--name-only", "--format=" + FMT],
                     capture_output=True, text=True, check=True).stdout
meta = {}
for reg in log.split("\x1e")[1:]:
    asunto, cuerpo, vig, fuente, archivos = reg.split("\x1f")
    if not re.match(r"\d{4}-\d\d-\d\d", vig):
        continue
    for d in {str(Path(a).parent) for a in archivos.split("\n") if re.match(r"(leyes|decretos|resoluciones)/", a)}:
        # OJO: la fecha del commit se recorta a 1970; la buena es el trailer In-force
        meta.setdefault(d, dict(titulo=cuerpo.strip().split("\n")[0], fecha=vig[:10], ocr="OCR" in fuente))

filas = []
with open(OUT / "textos.jsonl", "w") as fh:
    for d, m in sorted(meta.items()):
        p = REPO / d
        if not p.is_dir() or d == "leyes/2023/ley-4-23":     # copia parcial de la siguiente
            continue
        g = re.fullmatch(r"(ley|decreto|resolucion)-(\d+)-(\d+)(.*)", p.name)
        if not g:
            print("sin número, omitida:", d); continue
        tipo, n, y, extra = g.groups()
        y = int(y) if len(y) == 4 else (2000 if int(m["fecha"][:4]) >= 2000 and int(y) < 50 else 1900) + int(y)
        nid = f"{tipo}-{int(n)}-{y}" + extra
        if nid == "ley-659-2023":      # mal rotulada: su texto dice "Ley núm. 4-23" (deroga la 659 de 1944)
            nid, n, m = "ley-4-2023", 4, {**m, "titulo": "Ley 4-23, Orgánica de los Actos del Estado Civil", "fecha": "2023-01-18"}
        if tipo != "ley" and nid in {f["id"] for f in filas}:
            nid += "@" + p.name            # numeraciones distintas que coinciden
        arts = {a.stem: a.read_text() for a in sorted(p.glob("*.md"))}
        filas.append(dict(id=nid, tipo=tipo, num=int(n), ano=y, **m, n_archivos=len(arts), ruta=d))
        if nid != "ley-479-2008":
            fh.write(json.dumps(dict(id=nid, arts=arts), ensure_ascii=False) + "\n")
    # Los códigos viven fuera de leyes/. Dos textos son consolidaciones de la DGII: citan leyes futuras,
    # así que entran como nodo (con su fecha verdadera) pero sin texto del que extraer citas.
    for nid, num, ano, fecha, ruta, titulo, usar in [
        ("ley-97-2025", 97, 2025, "2025-12-10", "codigos/codigo-procesal-penal", "Código Procesal Penal", True),
        ("ley-74-2025", 74, 2025, "2026-08-05", "codigos/codigo-penal", "Código Penal", True),
        ("ley-11-1992", 11, 1992, "1992-05-16", "codigos/codigo-tributario", "Código Tributario", False)]:
        arts = {a.stem: a.read_text() for a in sorted((REPO / ruta).glob("*.md"))}
        filas.append(dict(id=nid, tipo="ley", num=num, ano=ano, titulo=titulo, fecha=fecha, ocr=False,
                          n_archivos=len(arts), ruta=ruta))
        if usar:
            fh.write(json.dumps(dict(id=nid, arts=arts), ensure_ascii=False) + "\n")
    for f in filas:
        f["fuente"] = "lexifina"
    tengo = {f["id"]: f for f in filas}
    alt, en_alt = open(OUT / "textos_alt.jsonl", "w"), set()
    descartes = Counter()

    def agregar(nid, tipo, num, ano, titulo, fecha, fuente, ruta, texto, usar=True):
        arts = partir(texto)
        n = len(arts)
        f = dict(id=nid, tipo=tipo, num=num, ano=ano, titulo=titulo, fecha=fecha, ocr=False, n_archivos=n, ruta=ruta, fuente=fuente)
        if nid in tengo:
            descartes[fuente, "ya estaba"] += 1
            if fuente == "LawCodex" and tipo == "ley" and tengo[nid]["fuente"] == "lexifina" and nid not in en_alt:
                en_alt.add(nid)
                alt.write(json.dumps(dict(id=nid, arts=arts), ensure_ascii=False) + "\n")
            return
        tengo[nid] = f
        filas.append(f)
        if usar:
            fh.write(json.dumps(dict(id=nid, arts=arts), ensure_ascii=False) + "\n")

    # --- LawCodex: un .md por norma, aunque muchos traen pegadas las siguientes. Primero la copia con archivo propio.
    propias, pegadas = [], []
    for tipo, carpeta in [("ley", "leyes"), ("resolucion", "resoluciones")]:
        for p in sorted((SRC / "lawcodex" / carpeta).glob("*/*.md")):
            _, cab, txt = p.read_text().split("---", 2)
            segs, ruta = segmentos(txt), f"{carpeta}/{p.parent.name}/{p.name}"
            for k, n, y, s in segs[1:]:
                f = fecha_de(s, y) if k != "decreto" else None
                if abs(y - int(p.parent.name)) > 1 or not f or len(s) < 600:
                    descartes["LawCodex pegadas", "decreto" if k == "decreto" else "sin fecha, cortas o de otro año"] += 1; continue
                tit = " ".join(re.split(r"(?i)G\. ?O\.|EL\s+CONGRESO", s[:1500])[0].split())[:400]
                pegadas.append((f"{k}-{n}-{y}", k, n, y, tit, f, "LawCodex", ruta, s))
            g = re.search(r"^identifier:.*?(\d+)-(\d+)", cab, re.M) or re.search(r"^title:.*?\b(\d+)-(\d\d)\b", cab, re.M)
            f = re.search(r"^date: '?(\d{4}-\d\d-\d\d)", cab, re.M)
            if not g or not f:
                descartes["LawCodex", "sin número o fecha"] += 1; continue
            y = int(g[2]); y = y if y > 99 else (2000 if y <= 26 else 1900) + y
            if abs(int(f[1][:4]) - y) > 1:              # número o fecha mal leídos en el tomo
                descartes["LawCodex", "año incoherente"] += 1; continue
            tit = " ".join(re.search(r"^title: (.*(?:\n  .*)*)", cab, re.M)[1].strip("'\"").split())
            propias.append((f"{tipo}-{int(g[1])}-{y}", tipo, int(g[1]), y, tit, f[1], "LawCodex", ruta, segs[0][3]))
    for lote in propias, pegadas:
        for x in sorted(lote, key=lambda x: -len(x[-1])):
            agregar(*x)

    # --- ley.do: un .json de metadatos y un .md por páginas
    for tipo, carpeta in [("ley", "leyes"), ("decreto", "decretos")]:
        for p in sorted((SRC / "leydo" / "datos" / carpeta).glob("*/*.json")):
            j = json.loads(p.read_text())
            md = SRC / "leydo" / j["ruta_markdown"]
            g = re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", j.get("fecha") or "")
            if not md.exists() or not g or not str(j["numero"]).isdigit() or abs(int(g[3]) - int(j["anio"])) > 1:
                descartes["ley.do", "sin texto, número o fecha"] += 1; continue
            txt = re.sub(r"(?m)^#+ P[áa]gina \d+.*$", "", md.read_text().split("## Texto", 1)[-1])
            tit = " ".join(re.split(r"(?i)considerando", txt)[0].split())[:300] if tipo == "ley" else j["titulo"]
            agregar(f"{tipo}-{int(j['numero'])}-{int(j['anio'])}", tipo, int(j["numero"]), int(j["anio"]), tit,
                    f"{g[3]}-{g[2]}-{g[1]}", "ley.do", j["ruta_markdown"], txt)

    # --- PDF sueltos de dos bots legales. La fecha es la que más repiten las normas que citan esa ley.
    lex, bot = SRC / "lexrd/backend/src/main/resources/knowledge-base", SRC / "leyesrdbot/sources_pdf"
    fh.flush()
    todo = open(OUT / "textos.jsonl").read()
    for nid, ruta, titulo in [
        ("ley-126-2002", lex / "consumo-comercio-tecnologia/ley-126-02-comercio-electronico.pdf", "Comercio Electrónico"),
        ("ley-20-2000", lex / "consumo-comercio-tecnologia/ley-20-00-propiedad-industrial.pdf", "Propiedad Industrial"),
        ("ley-358-2005", lex / "consumo-comercio-tecnologia/ley-358-05-proteccion-consumidor.pdf", "Protección al Consumidor"),
        ("ley-65-2000", lex / "consumo-comercio-tecnologia/ley-65-00-derecho-autor.pdf", "Derecho de Autor"),
        ("ley-1306-1937", lex / "familia-sucesiones/ley-1306-bis-divorcio.pdf", "Divorcio (1306-bis)"),
        ("ley-136-2003", lex / "familia-sucesiones/ley-136-03-codigo-nna.pdf", "Código de Niños, Niñas y Adolescentes"),
        ("ley-189-2001", lex / "familia-sucesiones/ley-189-01-filiacion.pdf", "Modifica el Código Civil (régimen matrimonial)"),
        ("ley-108-2005", lex / "inmuebles-vivienda/ley-108-05-registro-inmobiliario.pdf", "Registro Inmobiliario"),
        ("ley-4314-1955", lex / "inmuebles-vivienda/ley-4314-alquileres.pdf", "Depósitos de alquileres"),
        ("ley-5038-1958", bot / "ley_5038_condominios.pdf", "Condominios"),
        ("ley-183-2002", lex / "codigos-republica-dominicana/codigo-monetario-financiero.pdf", "Monetaria y Financiera"),
        ("ley-50-1988", lex / "penal-especial-ciberdelincuencia/ley-50-88-drogas.pdf", "Drogas y Sustancias Controladas"),
        ("ley-200-2004", lex / "administrativas-constitucionales/ley-200-04-libre-acceso-informacion-publica.pdf", "Libre Acceso a la Información")]:
        if nid in tengo or not ruta.exists():
            descartes["PDF", "ya estaba" if nid in tengo else "no encontrado"] += 1; continue
        n, y = map(int, nid.split("-")[1:])
        votos = Counter(re.findall(rf"(?<!\d){n}(?:-{y % 100:02d})?(?:-bis)?,?\s+(?:de fecha|del?)\s+(\d{{1,2}})\s+de\s+([a-z]+)\s+(?:de|del)(?: año)?\s+({y})", todo))
        votos = Counter({k: v for k, v in votos.items() if k[1] in MESES})
        if not votos and nid == "ley-1306-1937":
            votos = Counter({("21", "mayo", "1937"): 1})      # así la fecha la Ley 142 que la modifica
        if not votos:
            descartes["PDF", "sin fecha en las citas"] += 1; continue
        (d, m, _), v = votos.most_common(1)[0]
        txt = subprocess.run(["pdftotext", "-q", ruta, "-"], capture_output=True, text=True).stdout
        consolidado = len(re.findall(r"(?i)\((?:modificad|agregad)|modificado por", txt)) > 1
        print(f"PDF {nid}: {d} de {m} de {y} ({v} de {sum(votos.values())} citas){' [consolidado: sin texto]' if consolidado else ''}")
        agregar(nid, "ley", n, y, titulo, f"{y}-{MESES.index(m) + 1:02d}-{int(d):02d}", "PDF", ruta.name, txt, usar=not consolidado)

    # --- sentencias: solo como origen de citas (sin títulos: llevan nombres de personas)
    for p in sorted((SRC / "sentencias").glob("tribunal-*/*/*.md")):
        t = p.read_text()
        fecha = re.search(r"^date: \"?(\d{4}-\d\d-\d\d)", t, re.M)
        if fecha:
            agregar("sentencia-" + p.stem, "sentencia", 0, int(fecha[1][:4]), "", fecha[1], "sentencias", f"{p.parent.parent.name}/{p.name}", t.split("---", 2)[-1])
    alt.close()
    print("descartes:", {" / ".join(k): v for k, v in descartes.items()})
df = pd.DataFrame(filas)
df.loc[df.id == "ley-479-2008", "fecha"] = "2008-12-11"
t = df.titulo.str.replace(r"^.*?in force [\d-]+:?\s*", "", regex=True)
df["titulo"] = t.fillna("")
tl = df.titulo.str.lower()
df["presupuesto"] = (df.tipo == "ley") & tl.str.contains(r"presupuesto general|presupuesto de ingresos|ley de gastos p[uú]blicos")
assert df.id.is_unique, df[df.id.duplicated(keep=False)]
# contratos y ventas a particulares: el análisis no usa esos títulos y llevan nombres de personas
df.loc[(df.tipo == "resolucion") & (df.fuente == "LawCodex"), "titulo"] = ""
df.to_csv(OUT / "normas.csv", index=False)
print(df.groupby("tipo").agg(n=("id", "size"), desde=("fecha", "min"), hasta=("fecha", "max"), ocr=("ocr", "mean")))
print(df.groupby(["fuente", "tipo"]).size().to_string())
