"""A) ¿Cuánto dura una modificación de artículo?  B) ¿Cuánto tarda una ley en ser modificada?

Ventana: 2004 en adelante, el tramo continuo con cobertura alta (ver validar.py; faltan los tomos de 2002 y 2003).
Con otro año como argumento (2011, 1997) solo escribe cox_<año>.csv: comprueba si el resultado depende de la ventana. Censura a los 20 años o al
último día del corpus, como en el análisis uruguayo."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test, proportional_hazard_test
from estilo import *
B = Path(__file__).parents[1]; D, S = B / "datos", B / "salidas"
N = pd.read_csv(D / "normas.csv", parse_dates=["fecha"]).set_index("id")
E = pd.read_csv(D / "eventos.csv", dtype={"articulos": str}, parse_dates=["fecha"])
ANO = int(sys.argv[1]) if len(sys.argv) > 1 else 2004
PRINCIPAL = ANO == 2004
INI, FIN = pd.Timestamp(f"{ANO}-01-01"), N.fecha.max()
E = E[E.fecha >= INI]
tit = N.titulo.fillna("").str.lower()
fiscal = N.presupuesto | tit.str.contains(r"tribut|recaudator|impuest|fiscal|itbis|arancel")
X = E.assign(art=E.articulos.fillna("").str.split("|")).explode("art")
fin_ley = E[E.ley_completa].groupby("destino").fecha.min()
AN = 365.25


def cox(df, cols, nombre, cluster=None):
    cols = [c for c in cols if df[c].nunique() > 1]
    m = CoxPHFitter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.fit(df[["dur", "evento"] + cols + ([cluster] if cluster else [])], "dur", "evento", cluster_col=cluster, fit_options=dict(step_size=.3))
        ph = proportional_hazard_test(m, df[["dur", "evento"] + cols + ([cluster] if cluster else [])], time_transform="rank").summary.p
    r = m.summary[["exp(coef)", "exp(coef) lower 95%", "exp(coef) upper 95%", "p"]].copy()
    r.columns = ["HR", "ic_inf", "ic_sup", "p"]; r["p_prop_riesgos"] = ph
    r.insert(0, "modelo", nombre); r["n"] = len(df); r["eventos"] = int(df.evento.sum())
    print("\n", nombre, "| n", len(df), "eventos", int(df.evento.sum()), "| C", round(m.concordance_index_, 2)); print(r.drop(columns="modelo").round(3).to_string())
    return r.reset_index()


# ---------------- A: vida de cada modificación ----------------
A = X[X.art != ""].groupby(["destino", "art", "origen"]).agg(fecha=("fecha", "first"), parcial=("parcial", "all"),
        deroga=("tipo", lambda s: (s == "deroga").any())).reset_index()
filas = []
for (d, a), g in A.sort_values("fecha").groupby(["destino", "art"]):
    g = g.reset_index(drop=True)
    for i, r in g.iterrows():
        if r.deroga: continue
        sig = g[g.fecha > r.fecha]
        t1 = sig.fecha.iloc[0] if len(sig) else pd.NaT
        t2 = fin_ley.get(d, pd.NaT)
        if pd.notna(t2) and t2 <= r.fecha: t2 = pd.NaT
        t = min([x for x in (t1, t2) if pd.notna(x)], default=pd.NaT)
        filas.append(dict(destino=d, art=a, origen=r.origen, inicio=r.fecha, parcial=int(r.parcial), evento=int(pd.notna(t)),
            por="" if pd.isna(t) else "articulo" if t == t1 else "ley completa", dur=((t if pd.notna(t) else FIN) - r.fecha).days / AN))
A = pd.DataFrame(filas)
ley_pres = set(N.index[N.presupuesto]) | {"ley-243-2017", "ley-237-2020", "ley-297-2010", "ley-43-2026"}
print("modificaciones hechas por leyes de presupuesto:", A.origen.isin(ley_pres).sum(), "| a leyes que no son de presupuesto:",
      (A.origen.isin(ley_pres) & ~A.destino.isin(ley_pres)).sum())
print(A[A.origen.isin(ley_pres) & ~A.destino.isin(ley_pres)][["origen", "destino", "art", "dur", "evento"]].to_string())
A = A[~A.destino.isin(ley_pres) & (A.dur > 0)].copy()      # las leyes de presupuesto caducan solas cada año
A.loc[A.dur > 20, ["dur", "evento"]] = [20, 0]
A["fiscal"] = A.origen.map(fiscal).fillna(False).astype(int)
A["edad_ley"] = (A.inicio.dt.year - A.destino.str.extract(r"-(\d{4})$")[0].astype(float)).fillna(130) / 10
A["log_n_arts"] = np.log(A.groupby("origen").art.transform("size"))
if PRINCIPAL: A.to_csv(S / "supervivencia_A_modificaciones.csv", index=False)
print("\nA: n", len(A), "leyes modificadoras", A.origen.nunique(), A.por.value_counts().to_dict())
print("eventos por ley modificada:", A[A.evento == 1].groupby(["destino", "por"]).size().sort_values(ascending=False).head(12).to_dict())
A1 = A.assign(evento=(A.por == "articulo").astype(int))
sinc = A[A.destino != "ley-76-2002"]
cv = ["fiscal", "parcial", "edad_ley", "log_n_arts"]
R = [cox(A, cv, "A1 cualquier final", "origen"), cox(A1, cv, "A2 solo cambio del artículo", "origen"),
     cox(sinc, cv, "A3 = A1 sin el Código Procesal Penal", "origen"),
     cox(A1[A1.destino != "ley-11-1992"], cv, "A4 = A2 sin el Código Tributario", "origen")]

# ---------------- B: de la promulgación a la primera modificación ----------------
prim = E[~E.destino.str.endswith("s.f.")].groupby("destino").fecha.min()
L = N[(N.tipo == "ley") & (N.fecha >= INI) & ~tit.str.contains("modific|derog|enmiend")].copy()
L["t"] = L.index.map(prim); L.loc[L.t <= L.fecha, "t"] = pd.NaT
L["evento"] = L.t.notna().astype(int); L["dur"] = (L.t.fillna(FIN) - L.fecha).dt.days / AN
L = L[L.dur > 0]
L.loc[L.dur > 20, ["dur", "evento"]] = [20, 0]
L["presupuesto"] = L.presupuesto.astype(int); L["log_articulos"] = np.log(L.n_archivos.clip(1))
L["simbolica"] = tit[L.index].str.contains(r"designa|declara|nombre|d[ií]a nacional|reconoce|h[eé]roe|eleva|patrimonio|pensi[oó]n|erig|crea el (?:distrito )?municipi").astype(int)
L["de_lawcodex"] = (L.fuente == "LawCodex").astype(int)
L["grupo"] = np.where(L.presupuesto == 1, "presupuesto", np.where(L.simbolica == 1, "simbolica", "ordinaria"))
if PRINCIPAL: L[["titulo", "fecha", "t", "dur", "evento", "grupo", "n_archivos"]].to_csv(S / "supervivencia_B_leyes.csv")
print("\nB:", L.groupby("grupo").agg(n=("evento", "size"), eventos=("evento", "sum"), arts=("n_archivos", "median")))
R += [cox(L, ["presupuesto", "simbolica", "log_articulos"], "B1 leyes"), cox(L[L.presupuesto == 0], ["simbolica", "log_articulos"], "B2 leyes sin presupuesto"),
      cox(L[L.presupuesto == 0], ["simbolica", "log_articulos", "de_lawcodex"], "B3 = B2 controlando la fuente del texto")]
pd.concat(R).to_csv(S / ("cox.csv" if PRINCIPAL else f"cox_{ANO}.csv"), index=False)
if not PRINCIPAL: sys.exit()


def km(ax, grupos, titulo, ylab):
    for (nombre, d), c in zip(grupos, [AZUL, NARANJA, AGUA]):
        k = KaplanMeierFitter().fit(d.dur, d.evento, label=f"{nombre} (n={len(d)}, eventos={int(d.evento.sum())})")
        k.plot_survival_function(ax=ax, color=c, lw=2, ci_alpha=.13)
        print(nombre, {t: round(float(k.predict(t)), 3) for t in (1, 3, 5, 10, 15, 19)}, "mediana", k.median_survival_time_)
    ax.set_title(titulo); ax.set_ylim(0, 1.02); ax.set_xlabel("años"); ax.set_ylabel(ylab); ax.legend(loc="lower left")
    ax.yaxis.grid(True, color=REJILLA, lw=.8); ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))


print("\nKaplan-Meier")
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
km(ax[0], [("Ordinarias", L[L.grupo == "ordinaria"]), ("Presupuesto", L[L.grupo == "presupuesto"]), ("Simbólicas o particulares", L[L.grupo == "simbolica"])],
   "Leyes promulgadas desde 2004: sin ser modificadas", "siguen intactas")
km(ax[1], [("Todas", A), ("Sin el Código Procesal Penal", sinc)], "Modificaciones de artículos desde 2004: siguen en pie", "siguen vigentes")
fig.savefig(S / "fig3_supervivencia.png")
