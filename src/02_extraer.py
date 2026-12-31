"""datos/textos.jsonl -> datos/citas.csv, datos/eventos.csv, datos/historial.csv"""
import json
import re
from collections import Counter
from multiprocessing import cpu_count, get_context
from pathlib import Path
import pandas as pd
import referencias as R

D = Path(__file__).parents[1] / "datos"
N = pd.read_csv(D / "normas.csv").set_index("id")
T = {}
for l in open(D / "textos.jsonl"):
    r = json.loads(l)
    T[r["id"]] = {k: R.plegar(v) for k, v in r["arts"].items()}
res = R.Resolutor(N.index[N.tipo == "ley"])
for r in N[N.tipo == "ley"].itertuples():
    res.aprender(r.num, r.ano)
for i, arts in T.items():                       # primera pasada: qué año acompaña a cada número
    for t in arts.values():
        for _, _, n, s, y in R.crudas(t):
            n = n.replace(" ", "").replace(".", "").replace(",", "")
            if s:
                res.guion[int(n), int(s) if len(s) == 4 else R.siglo(int(s), int(N.fecha[i][:4]))] += 1
            elif y and y <= int(N.fecha[i][:4]) and int(n) <= 6300 and not (y >= 1985 and n.endswith("%02d" % (y % 100))):
                res.aprender(int(n), y)


def procesar(i):
    citas, evs, hist, f = Counter(), [], [], N.fecha[i]
    antes = sum(res.dudosas.values())
    tit = R.plegar(str(N.titulo[i]))
    for t in T[i].values():
        for _, _, d in R.menciones(t, f, res):
            if d != i and not (d[-4:].isdigit() and int(d[-4:]) > int(f[:4])):   # nadie cita el futuro
                citas[i, d] += 1
        hist += [(i, a, b) for a, b in R.historial(t, f, res)]
    if N.tipo[i] == "ley":
        tm = R.menciones(tit, f, res)
        dt = tm[0][2] if tm and "modific" in tit[:tm[0][0]] else None
        for k, t in T[i].items():
            if k != "preambulo":
                for e in R.modificaciones(t, f, res, i, dt):
                    evs.append(dict(origen=i, fecha=f, en=k, **{**e, "articulos": "|".join(e["articulos"])}))
        # El título también cuenta: "que introduce modificaciones a la Ley No. 294-11" (cambia montos, no artículos)
        ya = {(e["destino"]) for e in evs}
        for v in re.finditer(r"\b(?:modific(?!ad[oa])\w+|derogan?)\b", tit):
            zona = tit[v.start():v.start() + 260]
            for a, _, d in R.menciones(zona, f, res)[:1]:
                if d != i and d not in ya and not re.search(r"\b(?:decreto|reglamento)\b", zona[:a]):
                    ya.add(d)
                    total = bool(re.fullmatch(r"derogan?\s+(?:las?\s+)?", zona[:a]))
                    evs.append(dict(origen=i, fecha=f, en="titulo", tipo="deroga" if total else "modifica", destino=d,
                                    articulos="", parcial=not total, ley_completa=total, evidencia=zona[:200]))
    return citas, evs, hist, sum(res.dudosas.values()) - antes


citas, evs, hist, dud = Counter(), [], [], 0
with get_context("fork").Pool(cpu_count()) as pool:
    for c, e, h, x in pool.imap(procesar, list(T), chunksize=50):
        citas.update(c); evs += e; hist += h; dud += x
# segunda copia (LawCodex) de leyes que ya tenemos: mide si dos digitalizaciones dan los mismos eventos
alt = []
for l in open(D / "textos_alt.jsonl"):
    r = json.loads(l); i = r["id"]
    for k, t in r["arts"].items():
        if k != "preambulo":
            alt += [dict(origen=i, en=k, tipo=e["tipo"], destino=e["destino"], articulos="|".join(e["articulos"]))
                    for e in R.modificaciones(R.plegar(t), N.fecha[i], res, i)]
pd.DataFrame(alt).to_csv(D / "eventos_alt.csv", index=False)
C = pd.DataFrame([(a, b, n) for (a, b), n in citas.items()], columns=["origen", "destino", "menciones"])
C["tipo_origen"] = C.origen.map(N.tipo); C["fecha"] = C.origen.map(N.fecha)
C.to_csv(D / "citas.csv", index=False)
E = pd.DataFrame(evs); E.to_csv(D / "eventos.csv", index=False)
pd.DataFrame(hist, columns=["mencionado_en", "modificadora", "modificada"]).to_csv(D / "historial.csv", index=False)
print("citas", len(C), C.groupby("tipo_origen").size().to_dict()); print(E.groupby(["tipo", "parcial"]).size())
print("menciones sin año resoluble:", dud)
