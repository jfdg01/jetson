from pathlib import Path

from PIL import Image

ORIGEN = Path(__file__).resolve().parents[2] / "experiments/2026-07-21-detector-baseline/proof/qualitative-grid.png"
PANELES = ((22, 210, 658, 702), (1447, 751, 2008, 1242))
ALTO = 700
HUECO = 24

rejilla = Image.open(ORIGEN).convert("RGB")
paneles = []
for panel in PANELES:
    recorte = rejilla.crop(panel)
    paneles.append(recorte.resize((round(recorte.width * ALTO / recorte.height), ALTO), Image.LANCZOS))
figura = Image.new("RGB", (sum(p.width for p in paneles) + HUECO, ALTO), "white")
figura.paste(paneles[0], (0, 0))
figura.paste(paneles[1], (paneles[0].width + HUECO, 0))
figura.save(Path(__file__).with_suffix(".png"))
