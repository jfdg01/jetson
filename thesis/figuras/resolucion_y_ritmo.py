import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATOS = Path(__file__).resolve().parents[2] / "experiments/2026-07-24-resolution-decoupled-carry/runs/exp1/results.json"
AZUL, NARANJA, GRIS = "#257de0", "#f47230", "#555555"
ELEGIDO = 640

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

datos = json.loads(DATOS.read_text())
assert datos["n_clips"] == 38
tamanos = datos["sizes"]
PANELES = [
    ("ondevice_hz_median", 1, "Imágenes por segundo", 12),
    ("mean_held_frac", 100, "Pasos con el objetivo (%)", 100),
]

fig, ejes = plt.subplots(1, 2, figsize=(6.3, 2.5), gridspec_kw={"wspace": 0.28})
for ax, (campo, escala, rotulo, maximo) in zip(ejes, PANELES):
    valores = [datos["arms"][str(t)][campo] * escala for t in tamanos]
    ax.plot(tamanos, valores, color=AZUL, linewidth=2, marker="o", markersize=6)
    elegido = valores[tamanos.index(ELEGIDO)]
    ax.plot(ELEGIDO, elegido, color=NARANJA, marker="o", markersize=8)
    ax.annotate("640 píxeles", (ELEGIDO, elegido), xytext=(4, 9 if campo == "ondevice_hz_median" else -15),
                textcoords="offset points", fontsize=9)
    ax.set_ylim(0, maximo)
    ax.set_xticks(tamanos[::2])
    ax.set_xticklabels([f"{t:,}".replace(",", ".") for t in tamanos[::2]])
    ax.set_xlabel("Tamaño de la imagen (píxeles)")
    ax.set_ylabel(rotulo)
    ax.grid(axis="y", color="#dddddd", linewidth=0.6)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
