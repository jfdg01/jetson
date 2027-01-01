import json
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXPERIMENTOS = Path(__file__).resolve().parents[2] / "experiments"
EJEMPLOS = 439
SIN_DERIVA = {2.0: 374 / EJEMPLOS, 3.0: 363 / EJEMPLOS}
IMAGEN_COMPLETA = 64.0
DERIVAS = [0.0, 0.25, 0.5, 1.0]


def lineas(ruta):
    return [json.loads(linea) for linea in (EXPERIMENTOS / ruta).open()]


def iou(a, b):
    ancho = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    alto = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    comun = ancho * alto
    return comun / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - comun)


def acierto_de_la_caja_previa(deriva):
    azar = random.Random(0)
    aciertos = 0
    for fila in lineas("2026-07-21-detector-baseline/raw/owlv2.jsonl"):
        ancho, alto = fila["img_wh"]
        x0, y0, x1, y1 = (c / 100 * lado for c, lado in zip(fila["gt"], (ancho, alto) * 2))
        x1, y1 = max(x1, x0 + 1), max(y1, y0 + 1)
        angulo = azar.uniform(0, 2 * math.pi)
        paso = deriva * max(x1 - x0, y1 - y0)
        dx, dy = paso * math.cos(angulo), paso * math.sin(angulo)
        aciertos += iou((x0 + dx, y0 + dy, x1 + dx, y1 + dy), (x0, y0, x1, y1)) >= 0.25
    return 100 * aciertos / EJEMPLOS


medidas = json.loads((EXPERIMENTOS / "2026-06-25-roi-crop-anchor/perturb_summary.json").read_text())
modelo = {
    margen: [100 * inicio] + [100 * m["iou25"] for m in medidas if m["margin"] == margen]
    for margen, inicio in SIN_DERIVA.items()
}
previa = [acierto_de_la_caja_previa(d) for d in DERIVAS]
print(modelo, previa)

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ax = plt.subplots(figsize=(6.3, 3.4))
for y, color, marca, nombre in (
    (modelo[2.0], "#257de0", "o", "Modelo, recorte de margen 2"),
    (modelo[3.0], "#f47230", "s", "Modelo, recorte de margen 3"),
    (previa, "#555555", "^", "Caja previa, sin modelo"),
):
    ax.plot(DERIVAS, y, color=color, marker=marca, markersize=7, linewidth=2, label=nombre, zorder=3)
for deriva, valor, dx, dy in zip(DERIVAS, previa, (9, 9, 9, -36), (4, 3, 3, 14)):
    ax.annotate(f"{valor:.1f} %".replace(".", ","), (deriva, valor), xytext=(dx, dy),
                textcoords="offset points", fontsize=9, color="#333333")
ax.axhline(IMAGEN_COMPLETA, color="#777777", linewidth=1, linestyle=(0, (4, 3)))
ax.text(0.62, IMAGEN_COMPLETA - 6, "Modelo, imagen completa: 64,0 %", fontsize=9, color="#555555")
ax.set_xticks(DERIVAS, ["0", "0,25", "0,5", "1"])
ax.set_ylim(-3, 106)
ax.set_xlabel("Deriva de la caja previa (en lados mayores de la caja)")
ax.set_ylabel("IoU@0,25 (%)")
ax.grid(axis="y", color="#e4e4e4", linewidth=0.6)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="lower left", fontsize=9)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
