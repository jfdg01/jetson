import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = Path(__file__).resolve().parents[2] / "experiments/2026-07-04-warm-start-generalization/runs"
CLASES = {"car": "coche", "boat": "barco", "person": "persona", "bike": "bici", "wakeboard": "wakeboard"}


def puntuacion(brazo, clip):
    return json.loads((RUNS / f"{brazo}_{clip}" / "results.json").read_text())["warm"]


def nombre(clip):
    for ingles, espanol in CLASES.items():
        if clip.startswith(ingles):
            return espanol + " " + clip[len(ingles):].replace("_s", "s")


clips = [ruta.name[len("COLD_"):] for ruta in RUNS.glob("COLD_*")]
assert len(clips) == 25
filas = sorted(
    ((clip, puntuacion("WARM", clip), puntuacion("COLD", clip)) for clip in clips),
    key=lambda f: (f[2]["coverage"], f[1]["coverage"]),
)
superadas = [sum(f[i]["genuine_lock"] and f[i]["coverage"] >= 0.5 for f in filas) for i in (1, 2)]
assert superadas == [21, 5], superadas

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ax = plt.subplots(figsize=(6.3, 5.4))
for y, (clip, caliente, fria) in enumerate(filas):
    ax.plot([100 * fria["coverage"], 100 * caliente["coverage"]], [y, y], color="#dcdcdc", linewidth=1.5, zorder=1)
for indice, color, marca, etiqueta in (
    (1, "#257de0", "o", "En caliente"),
    (2, "#f47230", "s", "En frío"),
):
    for acertada in (True, False):
        puntos = [(100 * f[indice]["coverage"], y) for y, f in enumerate(filas) if f[indice]["genuine_lock"] == acertada]
        if puntos:
            ax.scatter(*zip(*puntos), marker=marca, s=42, zorder=3, linewidths=1.5, edgecolors=color,
                       facecolors=color if acertada else "white",
                       label=etiqueta + ("" if acertada else ", mal situada en la entrega"))
ax.axvline(50, color="#777777", linewidth=1, linestyle=(0, (4, 3)), zorder=0)
ax.set_yticks(range(len(filas)), [nombre(f[0]) for f in filas], fontsize=8.5)
ax.set_xlim(-3, 103)
ax.set_xlabel("Cobertura (% de las imágenes con IoU ≥ 0,25)")
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(frameon=False, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.45, 1.13), ncols=2)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
