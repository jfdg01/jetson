import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

RUNS = Path(__file__).resolve().parents[2] / "runs/p62_delivery"
CONDICIONES = [("warm_seed00_r0", "En caliente"), ("cold_seed00_r0", "En frío")]
INSTANTES = [(200, "2 s después de la orden"), (399, "12 s después de la orden")]
ORDEN_S = 8.0

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ejes = plt.subplots(2, 2, figsize=(6.3, 4.85), gridspec_kw={"wspace": 0.03, "hspace": 0.03})
for fila, (vuelo, condicion) in zip(ejes, CONDICIONES):
    filas = json.loads((RUNS / vuelo / "rows.json").read_text())
    for ax, (i, instante) in zip(fila, INSTANTES):
        registro = filas[i]
        assert registro["i"] == i
        assert abs(registro["t"] - ORDEN_S - int(instante.split()[0])) < 0.1
        ax.imshow(plt.imread(RUNS / vuelo / f"frame_{i:05d}.png"))
        for clave, color in (("gt", "#ffd21f"), ("deliver", "#ff2d2d")):
            if registro[clave]:
                x0, y0, x1, y1 = registro[clave]
                borde = 4 if clave == "gt" else 0
                ax.add_patch(Rectangle((x0 - borde, y0 - borde), x1 - x0 + 2 * borde, y1 - y0 + 2 * borde,
                                       fill=False, edgecolor=color, linewidth=1.6))
        ax.set_xlim(0, 640)
        ax.set_ylim(480, 0)
        ax.set_xticks([])
        ax.set_yticks([])
        for lado in ax.spines.values():
            lado.set_visible(False)
        if vuelo == CONDICIONES[0][0]:
            ax.set_title(instante, fontsize=10, pad=4)
    fila[0].set_ylabel(condicion, fontsize=10)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
