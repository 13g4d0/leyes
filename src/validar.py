"""Compara los eventos extraídos con las marcas '(Modificado por la Ley X)' que la DGII puso en
dos textos consolidados (Código Tributario y Ley 479-08): fuente independiente de nuestro extractor."""
import json, re, sys
from pathlib import Path
import pandas as pd
import referencias as R
REPO, D = Path(sys.argv[1]) / "lexifina", Path(__file__).parents[1] / "datos"
E = pd.read_csv(D / "eventos.csv", dtype={"articulos": str})
N = pd.read_csv(D / "normas.csv").set_index("id")
res = R.Resolutor(N.index[N.tipo == "ley"])
filas = []
for ley, ruta in [("ley-11-1992", "codigos/codigo-tributario"), ("ley-479-2008", "leyes/2008/ley-479-08")]:
    for p in (REPO / ruta).glob("articulo-*.md"):
        t = R.plegar(p.read_text())
        for m in re.finditer(r"\((?:modificad|agregad|derogad|sustituid|anadid)[^)]{0,200}", t):
            for _, _, d in R.menciones(m.group(), "2012-12-31", res)[:1]:
                filas.append((d, ley, p.stem.replace("articulo-", "").lstrip("0")))
M = set(filas)
x = E.assign(a=E.articulos.str.split("|")).explode("a")
X = set(zip(x.origen, x.destino, x.a))
en = {m for m in M if m[0] in N.index}
print("marcas por ley:", pd.Series([m[0] for m in en]).value_counts().to_dict())
print("marcas DGII (ley, artículo):", len(M), "| de leyes presentes en el corpus:", len(en))
print("leyes marcadas ausentes del corpus:", sorted({m[0] for m in M - en}))
ok = en & X
print(f"exhaustividad (recall) sobre leyes presentes: {len(ok)}/{len(en)} = {len(ok)/len(en):.0%}")
print("no detectadas:", sorted(en - X)[:40])
# acuerdo entre dos digitalizaciones independientes (lexifina y LawCodex) de las mismas leyes
A = pd.read_csv(D / "eventos_alt.csv", dtype={"articulos": str})
ambas = {json.loads(l)["id"] for l in open(D / "textos_alt.jsonl")} - set(N.index[N.fuente != "lexifina"]) - {"ley-11-1992", "ley-479-2008"}
def conj(d):
    d = d[d.origen.isin(ambas) & (d.en != "titulo")]
    d = d.assign(a=d.articulos.fillna("").str.split("|")).explode("a")
    return set(zip(d.origen, d.destino, d.a))
u, v = conj(E), conj(A)
print(f"\ndos copias de {len(ambas)} leyes: {len(u)} cambios en lexifina, {len(v)} en LawCodex, {len(u & v)} iguales")
# cobertura del corpus: ¿las leyes modificadoras que citan otras normas están?
H = pd.read_csv(D / "historial.csv").drop_duplicates(["modificadora", "modificada"])
H = H[H.modificadora.str.match(r"ley-\d+-\d{4}$")]
H["ano"] = H.modificadora.str[-4:].astype(int); H["esta"] = H.modificadora.isin(N.index)
H = H.drop_duplicates("modificadora")
c = H.groupby(pd.cut(H.ano, [1899, 1939, 1962, 1977, 1984, 1996, 2001, 2003, 2010, 2027], labels=["<1940","1940-62","1963-77","1978-84","1985-96","1997-2001","2002-03","2004-10","2011-26"]), observed=False).esta.agg(["size", "mean"])
print("\ncobertura: leyes modificadoras citadas por terceros que están en el corpus\n", c.round(2)); c.to_csv(D / "cobertura.csv")
print("ausentes 1997+:", H[(H.ano > 1996) & ~H.esta].modificadora.tolist())
