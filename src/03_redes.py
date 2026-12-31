"""Grafo ley -> ley por períodos, centralidades, figuras y exportación a Gephi."""
from pathlib import Path
import networkx as nx, pandas as pd
from estilo import *
B = Path(__file__).parents[1]; D, S = B / "datos", B / "salidas"
N = pd.read_csv(D / "normas.csv").set_index("id")
C, E = pd.read_csv(D / "citas.csv"), pd.read_csv(D / "eventos.csv")
NOMBRES = {"ley-76-2002": "76-02 Código Procesal Penal (2002)", "ley-11-1992": "11-92 Código Tributario", "ley-87-2001": "87-01 Seguridad Social",
    "ley-479-2008": "479-08 Sociedades", "ley-16-1992": "16-92 Código de Trabajo", "ley-41-2008": "41-08 Función Pública",
    "ley-247-2012": "247-12 Administración Pública", "ley-107-2013": "107-13 Procedimiento Administrativo", "ley-340-2006": "340-06 Compras y Contrataciones",
    "ley-1-2012": "1-12 Estrategia Nacional de Desarrollo", "ley-423-2006": "423-06 Orgánica de Presupuesto", "ley-200-2004": "200-04 Acceso a la Información",
    "ley-176-2007": "176-07 Municipios", "ley-64-2000": "64-00 Medio Ambiente", "ley-5220-1960": "5220 División Territorial", "ley-136-2003": "136-03 Código de NNA",
    "ley-567-2005": "567-05 Tesorería", "ley-6-2006": "6-06 Crédito Público", "ley-10-2007": "10-07 Control Interno", "ley-498-2006": "498-06 Planificación",
    "ley-494-2006": "494-06 Hacienda", "ley-133-2011": "133-11 Ministerio Público", "ley-14-1994": "14-94 Protección de Menores",
    "ley-2439-1950": "2439 Nombres de vías y lugares", "ley-49-1966": "49-66 (modifica la 2439)", "ley-41-2000": "41-00 Cultura",
    "ley-8-1990": "8-90 Zonas Francas", "ley-344-1943": "344 Expropiaciones", "ley-379-1981": "379-81 Pensiones del Estado",
    "ley-107-2013": "107-13 Procedimiento Administrativo", "codigo-civil": "Código Civil", "codigo-penal-1884": "Código Penal (1884)", "codigo-comercio": "Código de Comercio",
    "codigo-procedimiento-civil": "Código de Proc. Civil", "ley-66-1997": "66-97 Educación", "ley-496-2006": "496-06 Economía y Planificación",
    "ley-10-2004": "10-04 Cámara de Cuentas", "ley-126-2001": "126-01 Contabilidad Gubernamental", "ley-125-2001": "125-01 Electricidad"}
nom = lambda i: NOMBRES.get(i, i.replace("ley-", "").replace("codigo-", "Código "))
L = C[(C.tipo_origen == "ley") & ~C.destino.str.endswith("s.f.")]
mods = set(zip(E.origen, E.destino))
PER = {"todo": ("1900", "2100"), "1940-1962": ("1940", "1963"), "1978-1984": ("1978", "1985"), "2011-2026": ("2011", "2027")}


def grafo(a, b):
    G = nx.DiGraph()
    x = L[(L.fecha >= a) & (L.fecha < b)]
    for i in N.index[(N.tipo == "ley") & (N.fecha >= a) & (N.fecha < b)]:
        G.add_node(i)
    for r in x.itertuples():
        G.add_edge(r.origen, r.destino, weight=int(r.menciones), tipo="modifica" if (r.origen, r.destino) in mods else "cita")
    for i in G:
        G.nodes[i].update(label=nom(i), en_corpus=int(i in N.index), titulo=str(N.titulo.get(i, ""))[:160])
    return G


res, tablas = [], []
for p, (a, b) in PER.items():
    G = grafo(a, b)
    gi, pr = dict(G.in_degree()), nx.pagerank(G, weight=None)
    bt = nx.betweenness_centrality(G, k=None)
    comp = max(nx.weakly_connected_components(G), key=len)
    fuentes = [i for i in G if i in N.index and a <= N.fecha[i] < b]
    s = sorted(gi.values(), reverse=True); top1 = sum(s[: max(1, len(s) // 100)]) / sum(s)
    res.append(dict(periodo=p, leyes_fuente=len(fuentes), nodos=len(G), aristas=G.number_of_edges(),
        modifica=sum(d["tipo"] == "modifica" for *_, d in G.edges(data=True)),
        citas_por_ley=round(G.number_of_edges() / len(fuentes), 2), pct_componente_gigante=round(100 * len(comp) / len(G), 1),
        pct_citas_al_1pct_top=round(100 * top1, 1)))
    t = pd.DataFrame(dict(id=list(G), nombre=[nom(i) for i in G], citada_por=[gi[i] for i in G], cita_a=[G.out_degree(i) for i in G],
        pagerank=[pr[i] for i in G], intermediacion=[bt[i] for i in G])); t.insert(0, "periodo", p)
    tablas.append(t.sort_values("citada_por", ascending=False))
    nx.write_gexf(G, S / f"red_{p}.gexf")
R = pd.DataFrame(res); R.to_csv(S / "redes_resumen.csv", index=False); print(R.to_string(index=False))
T = pd.concat(tablas); T.to_csv(S / "redes_centralidad.csv", index=False)
dec = C[(C.tipo_origen == "decreto") & (C.fecha >= "2011")].groupby("destino").origen.nunique().sort_values(ascending=False)
dec.rename("decretos").to_csv(S / "leyes_invocadas_por_decretos.csv")
for p in PER: print("\n", p); print(T[T.periodo == p].head(12)[["id", "nombre", "citada_por", "pagerank", "intermediacion"]].round(4).to_string(index=False))
print("\ndecretos 2011+\n", dec.head(12).to_string())
print("mayor intermediación:", T[T.periodo == "2011-2026"].nlargest(8, "intermediacion")[["id", "intermediacion"]].values.tolist())

# figura 1: más citadas
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2)); plt.subplots_adjust(wspace=.75)
x = T[T.periodo == "2011-2026"].head(12)[::-1]
for a_, et, v, ti in [(ax[0], x.nombre, x.citada_por, "Leyes que citan cada norma, 2011-2026"),
                      (ax[1], [nom(i) for i in dec.index[:12]][::-1], dec.values[:12][::-1], "Decretos que invocan cada norma, 2011-2026")]:
    a_.barh(range(len(v)), v, color=AZUL, height=.62); a_.set_yticks(range(len(v)), et, color=TINTA); a_.set_title(ti)
    a_.spines["bottom"].set_visible(False); a_.set_xticks([]); a_.tick_params(length=0)
    for k, q in enumerate(v): a_.text(q + max(v) * .01, k, int(q), va="center", color=GRIS)
fig.savefig(S / "fig1_mas_citadas.png"); plt.close()

# figura 2: red 2011-2026, núcleo denso
G = grafo(*PER["2011-2026"])
H = nx.k_core(G.to_undirected(), 5); G = G.subgraph(max(nx.connected_components(H), key=len)).copy()
pos = nx.kamada_kawai_layout(G.to_undirected())
gi = dict(G.in_degree()); fig, ax = plt.subplots(figsize=(13, 11))
for tp, col, w, al in [("cita", "#b5b5b5", .4, .35), ("modifica", NARANJA, 1.1, .85)]:
    nx.draw_networkx_edges(G, pos, [(u, v) for u, v, d in G.edges(data=True) if d["tipo"] == tp], edge_color=col, width=w, alpha=al, arrowsize=6, node_size=30, ax=ax)
nx.draw_networkx_nodes(G, pos, node_size=[12 + 5 * gi[i] for i in G], node_color=AZUL, edgecolors="white", linewidths=.7, ax=ax)
puestas = []
for i in sorted(G, key=gi.get, reverse=True)[:16]:
    x0, y0 = pos[i]; y = y0 + .03
    while any(abs(y - b) < .05 and abs(x0 - a_) < .42 for a_, b in puestas): y += .025
    if y - y0 > .12: continue            # sin hueco cerca: mejor sin etiqueta
    puestas.append((x0, y))
    ax.annotate(nom(i), (x0, y0), (x0, y), fontsize=8.5, ha="center", va="bottom", bbox=dict(fc="white", ec="none", alpha=.85, pad=.8),
                arrowprops=dict(arrowstyle="-", color=GRIS, lw=.5))
ax.plot([], [], color="#b5b5b5", label="cita"); ax.plot([], [], color=NARANJA, label="modifica o deroga"); ax.legend(loc="lower left")
ax.set_title(f"Red de leyes dominicanas, 2011-2026: núcleo de {len(G)} normas con 5 o más vínculos (tamaño = citas recibidas en el núcleo)"); ax.axis("off")
fig.savefig(S / "fig2_red_2011_2026.png")
