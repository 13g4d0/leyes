import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
AZUL, NARANJA, AGUA, TINTA, GRIS, REJILLA = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "font.size": 10, "text.color": TINTA,
    "axes.labelcolor": GRIS, "xtick.color": GRIS, "ytick.color": GRIS, "axes.edgecolor": REJILLA, "axes.grid": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 12,
    "axes.titleweight": "bold", "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
