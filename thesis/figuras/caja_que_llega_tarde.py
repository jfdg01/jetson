import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

EXPERIMENTOS = Path(__file__).resolve().parents[2] / "experiments"
UAV123 = EXPERIMENTOS / "2026-07-03-real-video-replay/data/UAV123"
RUNS = EXPERIMENTOS / "2026-07-23-e18-n25-replication/runs"
CLIPS = {"car9": "«the white car»", "bike1": "«the cyclist»"}

for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ejes = plt.subplots(2, 2, figsize=(6.3, 3.75), gridspec_kw={"wspace": 0.03, "hspace": 0.16})
for fila, (clip, frase) in zip(ejes, CLIPS.items()):
    meta = json.loads((RUNS / f"COLD_{clip}" / "results.json").read_text())["meta"]
    verdad = (UAV123 / f"anno/UAV123/{clip}.txt").read_text().split()
    for ax, imagen in zip(fila, (0, meta["deliver_frame"])):
        ax.imshow(plt.imread(UAV123 / f"data_seq/UAV123/{clip}/{imagen + 1:06d}.jpg"))
        x, y, ancho, alto = (float(v) for v in verdad[imagen].split(","))
        ax.add_patch(Rectangle((x, y), ancho, alto, fill=False, edgecolor="#00e06a", linewidth=1.6))
        x0, y0, x1, y1 = meta["seed_box"]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, edgecolor="#ff7a1f", linewidth=1.6))
        segundos = f"{imagen / 30:.1f}".replace(".", ",")
        ax.set_title(f"{frase}, {segundos} s", fontsize=9, pad=3)
        ax.axis("off")
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
