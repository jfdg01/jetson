from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = Path(__file__).resolve().parents[2] / "experiments/2026-07-03-mask-identity/runs"
FPS = 20
ESCENAS = [
    ("mk-decoy-a", 60, "Los dos coches"),
    ("ctl-decoy", 100, "Sin comprobar el color"),
    ("mk-decoy-a", 100, "Con el color de la máscara"),
]


def fotograma(carpeta, segundo):
    video = cv2.VideoCapture(str(RUNS / carpeta / "trial.mp4"))
    ultimo = int(video.get(cv2.CAP_PROP_FRAME_COUNT)) - 5
    video.set(cv2.CAP_PROP_POS_FRAMES, min(segundo * FPS, ultimo))
    leido, imagen = video.read()
    assert leido
    return cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)


for fuente in Path.home().glob(".local/share/fonts/Source_Serif_4/**/*.ttf"):
    matplotlib.font_manager.fontManager.addfont(str(fuente))
plt.rcParams.update({"font.family": "Source Serif 4", "font.size": 10})

fig, ejes = plt.subplots(1, 3, figsize=(6.3, 1.9), gridspec_kw={"wspace": 0.03})
for ax, (carpeta, segundo, titulo) in zip(ejes, ESCENAS):
    ax.imshow(fotograma(carpeta, segundo))
    ax.set_title(titulo, fontsize=9, pad=3)
    ax.axis("off")
fig.savefig(Path(__file__).with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0)
