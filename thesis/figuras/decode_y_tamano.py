import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[2] / "experiments"
BARRIDO = RAIZ / "2026-06-13-model-capability-sweep/raw"
GEMMA = RAIZ / "2026-06-14-gemma-family-sweep/raw"

GENERAL = {
    "2026-06-13_msweep01": ("Qwen2.5-0.5B", (8, 0), "left"),
    "2026-06-13_msweep02": ("Llama-3.2-1B", (8, 0), "left"),
    "2026-06-13_msweep03": ("Qwen2.5-1.5B", (8, 0), "left"),
    "2026-06-13_msweep04": ("Gemma-2-2B", (-2, 9), "left"),
    "2026-06-13_msweep05": ("Qwen2.5-3B", (-8, -3), "right"),
    "2026-06-13_msweep06": ("Llama-3.2-3B", (-6, -13), "right"),
    "2026-06-13_msweep07": ("Phi-3.5-mini", (8, 2), "left"),
    "2026-06-13_msweep08": ("Mistral-7B", (-8, -3), "right"),
    "2026-06-13_msweep09": ("Qwen2.5-7B", (-6, -13), "right"),
    "2026-06-13_msweep10": ("Llama-3.1-8B", (8, -4), "left"),
}
FAMILIA = {
    "2026-06-14_gsweepG1": ("Gemma-3-270M", (8, 0), "left"),
    "2026-06-14_gsweepG2": ("Gemma-3-4B", (6, -13), "left"),
    "2026-06-14_gsweepG3": ("Gemma-4-E2B", (8, 2), "left"),
    "2026-06-14_gsweepG4": ("Gemma-4-E4B", (8, 2), "left"),
}


def punto(carpeta, unidad):
    with open(carpeta / f"{unidad}_bench.csv") as f:
        for fila in csv.DictReader(f):
            if fila["n_gen"] == "128" and fila["n_prompt"] == "0":
                return int(fila["model_size"]) / 1e9, float(fila["avg_ts"])
    raise ValueError(unidad)


plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})
for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))

fig, ax = plt.subplots(figsize=(6.3, 3.9))
for carpeta, unidades, color, marca, nombre in (
    (BARRIDO, GENERAL, "#257de0", "o", "Barrido general (Q4_K_M)"),
    (GEMMA, FAMILIA, "#f47230", "s", "Familia Gemma (Q8_0 y q4_0)"),
):
    puntos = {u: punto(carpeta, u) for u in unidades}
    ax.scatter(*zip(*puntos.values()), s=42, color=color, marker=marca,
               edgecolor="white", linewidth=1, label=nombre, zorder=3)
    for unidad, (texto, desvio, lado) in unidades.items():
        print(texto, *puntos[unidad])
        ax.annotate(texto, puntos[unidad], xytext=desvio, ha=lado, va="center",
                    textcoords="offset points", fontsize=8, color="#333333")

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(0.22, 9)
ax.set_ylim(6, 130)
ax.set_xticks([0.25, 0.5, 1, 2, 4, 8], ["0,25", "0,5", "1", "2", "4", "8"])
ax.set_yticks([10, 20, 50, 100], ["10", "20", "50", "100"])
ax.minorticks_off()
ax.set_xlabel("Tamaño de los pesos (GB)")
ax.set_ylabel("Decode (tok/s)")
ax.grid(color="#e4e4e4", linewidth=0.6)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="lower left", fontsize=9)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
