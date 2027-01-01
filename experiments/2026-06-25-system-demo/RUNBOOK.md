# Demo de la permanencia del objeto: sin memoria contra re-ID

`runners/sitl/permanence_viz.py` dibuja una animación con los dos métodos lado a lado, a partir del
clip `crossing_occlusion` de T1. ByteTrack, sin memoria, pasa el seguimiento al señuelo (en rojo,
"WRONG"). La re-ID por apariencia lo rechaza ("SEARCHING…") y recupera el objetivo real (en verde).

```bash
.venv-ft/bin/python runners/sitl/permanence_viz.py              # → experiments/2026-06-24-t2-permanence/permanence.gif
.venv-ft/bin/python runners/sitl/permanence_viz.py --selfcheck
```

La animación reproduce este resultado: sin memoria, pureza 0,72 y 1 cambio de identidad; con re-ID,
pureza 1,00 y 0 cambios. El clip es cinemático, de simulación, y solo lleva etiquetas: no usa el VLM.
