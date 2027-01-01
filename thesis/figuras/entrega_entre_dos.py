import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = Path(__file__).resolve().parents[2] / "experiments/2026-07-20-n25-select/runs"
ESCENAS = [
    ("DSC_SWAP_bike1_750", True, "«the cyclist in the yellow shirt»", (310, 330, 480, 270)),
    ("DSC_SWAP_car18_150", False, "«the black SUV»", (650, 160, 540, 304)),
]

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ejes = plt.subplots(1, 2, figsize=(6.3, 1.95), gridspec_kw={"wspace": 0.03})
for ax, (celda, superada, frase, (x, y, ancho, alto)) in zip(ejes, ESCENAS):
    resultado = json.loads((RUNS / celda / "results.json").read_text())
    assert resultado["pass"] == superada
    ax.imshow(plt.imread(RUNS / celda / "deliver.png")[y:y + alto, x:x + ancho])
    ax.set_title(frase, fontsize=9, pad=3)
    ax.axis("off")
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
