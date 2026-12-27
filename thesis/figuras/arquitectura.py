from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

AZUL, NARANJA, VERDE, GRIS = "#257de0", "#f47230", "#00b894", "#555555"
ANCHO, ALTO = 1.62, 0.78

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 9})

CAJAS = {
    "operador": (0, 1.75, "Operador", "orden en texto", GRIS),
    "camara": (0, 0.2, "Cámara", "a bordo", GRIS),
    "vlm": (2.3, 1.75, "VLM", "localiza, 4 a 5 s", NARANJA),
    "sam2": (2.3, 0.2, "SAM2", "mantiene la caja", AZUL),
    "ranura": (4.6, 0.2, "Última caja", "la más reciente", GRIS),
    "control": (4.6, 1.75, "Controlador", "lazo a 20 Hz", VERDE),
    "dron": (7.15, 1.75, "Autopiloto", "mueve el dron", VERDE),
}

fig, ax = plt.subplots(figsize=(6.3, 2.15))
for x, y, nombre, detalle, color in CAJAS.values():
    ax.add_patch(FancyBboxPatch((x, y), ANCHO, ALTO, boxstyle="round,pad=0,rounding_size=0.08",
                                facecolor="white", edgecolor=color, linewidth=1.8))
    ax.text(x + ANCHO / 2, y + 0.51, nombre, ha="center", va="center", fontsize=10, fontweight="bold")
    ax.text(x + ANCHO / 2, y + 0.22, detalle, ha="center", va="center", fontsize=8)


def flecha(desde, hasta, rotulo="", dx=0.0, dy=0.12):
    ax.annotate("", hasta, desde, arrowprops={"arrowstyle": "-|>", "color": GRIS, "linewidth": 1.2, "shrinkA": 0, "shrinkB": 0})
    ax.text((desde[0] + hasta[0]) / 2 + dx, (desde[1] + hasta[1]) / 2 + dy, rotulo, ha="center", va="center", fontsize=8)


MEDIO_ALTO, MEDIO_BAJO = 1.75 + ALTO / 2, 0.2 + ALTO / 2
flecha((ANCHO, MEDIO_ALTO), (2.3, MEDIO_ALTO), "frase")
flecha((ANCHO, 0.2 + ALTO), (2.3, 1.75), "imagen", dx=-0.32)
flecha((ANCHO, MEDIO_BAJO), (2.3, MEDIO_BAJO), "vídeo")
flecha((2.3 + ANCHO / 2, 1.75), (2.3 + ANCHO / 2, 0.2 + ALTO), "caja inicial", dx=0.6, dy=0)
flecha((2.3 + ANCHO, MEDIO_BAJO), (4.6, MEDIO_BAJO), "caja")
flecha((4.6 + ANCHO / 2, 0.2 + ALTO), (4.6 + ANCHO / 2, 1.75))
flecha((4.6 + ANCHO, MEDIO_ALTO), (7.15, MEDIO_ALTO), "MAVLink", dy=0.2)
ax.set_xlim(-0.03, 7.15 + ANCHO + 0.03)
ax.set_ylim(0.15, 2.58)
ax.axis("off")
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
