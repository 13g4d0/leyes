"""Clon de lexifina/dominican-republic-law -> datos/normas.csv y datos/textos.jsonl"""
import json, re, subprocess, sys
from pathlib import Path
import pandas as pd

REPO, OUT = Path(sys.argv[1]), Path(__file__).parents[1] / "datos"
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
df = pd.DataFrame(filas)
df.loc[df.id == "ley-479-2008", "fecha"] = "2008-12-11"
t = df.titulo.str.replace(r"^.*?in force [\d-]+:?\s*", "", regex=True)
df["titulo"] = t
tl = t.str.lower()
df["presupuesto"] = (df.tipo == "ley") & tl.str.contains(r"presupuesto general|presupuesto de ingresos|ley de gastos p[uú]blicos")
assert df.id.is_unique, df[df.id.duplicated(keep=False)]
df.to_csv(OUT / "normas.csv", index=False)
print(df.groupby("tipo").agg(n=("id", "size"), desde=("fecha", "min"), hasta=("fecha", "max"), ocr=("ocr", "mean")))
