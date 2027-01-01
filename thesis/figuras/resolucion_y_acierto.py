from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

EJEMPLOS = 439
IMAGENES = 316
ESCALERA = {512: 18, 768: 47, 1024: 133, 1280: 170}
AJUSTADO = {1024: 261}


def wilson(aciertos):
    p, z, n = aciertos / EJEMPLOS, 1.959964, IMAGENES
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    radio = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
    return 100 * p, 100 * (centro - radio), 100 * (centro + radio)


for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ax = plt.subplots(figsize=(6.3, 3.4))
for serie, color, marca, nombre in (
    (ESCALERA, "#257de0", "o", "Qwen2-VL-2B sin ajuste"),
    (AJUSTADO, "#f47230", "s", "Qwen2-VL-2B con LoRA"),
):
    valores = {lado: wilson(k) for lado, k in serie.items()}
    y = [v[0] for v in valores.values()]
    error = [[v[0] - v[1] for v in valores.values()], [v[2] - v[0] for v in valores.values()]]
    ax.errorbar(list(valores), y, yerr=error, color=color, marker=marca, markersize=7,
                linewidth=2, elinewidth=1.2, capsize=4, label=nombre, zorder=3)
    for lado, (p, bajo, alto) in valores.items():
        print(nombre, lado, round(p, 1), round(bajo, 1), round(alto, 1))
        ax.annotate(f"{p:.1f} %".replace(".", ","), (lado, p), xytext=(9, 7 if lado == 512 else -11),
                    textcoords="offset points", fontsize=9, color="#333333")

ax.axhline(20, color="#777777", linewidth=1, linestyle=(0, (4, 3)))
ax.text(500, 21.5, "Umbral: 20 %", fontsize=9, color="#555555")
ax.set_xticks(list(ESCALERA), ["512", "768", "1.024", "1.280"])
ax.set_xlim(480, 1375)
ax.set_ylim(0, 70)
ax.set_xlabel("Lado mayor máximo de la imagen (píxeles)")
ax.set_ylabel("IoU@0,25 (%)")
ax.grid(axis="y", color="#e4e4e4", linewidth=0.6)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="upper left", fontsize=9)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
