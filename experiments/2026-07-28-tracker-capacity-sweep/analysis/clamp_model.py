#!/usr/bin/env python3
"""The clamp changes the next window. Does the model notice?

    analysis/clamp_model.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check

Pre-registered in notes/PREREG-el-clamp-visto-por-el-modelo.md. Notes 51 and 52 looked at what comes
out of the clamp (box, geometry channel). This looks at what goes in: the clamped box is written back
into `self.t.state`, so the NEXT window is cropped from a different box in 14-17% of frames, and
`conf`/`conf_cos` are the only record of what the model saw there.

No bands and no fitting -- `asym_clamp` only exists on UAV123, so anything calibrated there would
favour whichever arm it was calibrated on.

Zero device time: reads JSON that is already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from clamp_eval import rows_of  # noqa: E402
from deform_presence import auc_pres  # noqa: E402
from wingrid import holm  # noqa: E402

ARMS = {"clamp": "asym_clamp", "base": "asym_b"}
CH = ("conf_cos", "conf")


def channels(d: Path, arm: str, seq: str) -> dict:
    gt = data.boxes(seq)
    pres = np.array([g is not None for g in gt])
    rows = rows_of(d, arm, seq)
    out = {}
    for k in CH:
        v = np.array([rows.get(i, {}).get(k, np.nan) for i in range(len(gt))], float)
        lvl = v[pres & np.isfinite(v)]
        out[k] = auc_pres(pres, v)
        out[k + "_lvl"] = float(np.median(lvl)) if len(lvl) else float("nan")
        out[k + "_miss"] = int((~np.isfinite(v)).sum())
    return out


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    dirs = {"clamp": cd, "base": bd}
    out = {}
    for p in sorted(cd.glob("asym_clamp__*.json")):
        seq = p.name.split("__")[1][:-5]
        if (bd / f"asym_b__{seq}.json").exists():
            out[seq] = {t: channels(dirs[t], ARMS[t], seq) for t in ARMS}
    return out


def self_check(res: dict, base_dir: str) -> None:
    pres = np.array([True] * 10 + [False] * 10)
    assert auc_pres(pres, np.arange(20.0)) == 0.0 and auc_pres(pres, np.arange(20.0)[::-1]) == 1.0
    assert auc_pres(pres, np.zeros(20)) == 0.5
    s = list(res)[0]
    again = channels(Path(base_dir), "asym_b", s)
    assert all(again[k] == res[s]["base"][k] or np.isnan(again[k]) for k in CH)
    dead = [q for q in res if not np.isfinite(res[q]["clamp"]["conf_lvl"])]
    assert not dead, dead
    print(f"self-check ok: auc_pres da 1.0, 0.0 y 0.5 en los tres casos a mano, el mismo brazo "
          f"contra si mismo da diferencia cero, y las {len(res)} secuencias tienen nivel de conf en "
          "presentes.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = build(a.clamp, a.base)
    if a.self_check:
        self_check(res, a.base)

    print(f"\nCanales que el dispositivo ya escribe, sobre las {len(res)} secuencias pareadas de "
          "UAV123. Sin bandas y sin ajuste.")
    print(f"\n    {'brazo':11s} {'canal':10s} {'n':>4s} {'auc_pres':>9s} {'nivel en presentes':>19s}")
    for t in ("base", "clamp"):
        for k in CH:
            v = [res[s][t][k] for s in res if np.isfinite(res[s][t][k])]
            lv = [res[s][t][k + "_lvl"] for s in res if np.isfinite(res[s][t][k + "_lvl"])]
            print(f"    {ARMS[t]:11s} {k:10s} {len(v):4d} {np.median(v):9.3f} {np.median(lv):19.3f}")

    print("\nFamilia Holm de 2 (H1, H2)")
    pairs = []
    for k in CH:
        ks = [s for s in sorted(res)
              if np.isfinite(res[s]["clamp"][k]) and np.isfinite(res[s]["base"][k])]
        pairs.append((ks, np.array([res[s]["clamp"][k] - res[s]["base"][k] for s in ks])))
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for _, d in pairs]
    qs = holm(ps)
    for i, (k, canal) in enumerate(((CH[0], "el coseno"), (CH[1], "el pico"))):
        ks, d = pairs[i]
        m = float(np.median(d))
        v = (f"el clamp mejora {canal} como canal" if m >= 0.03 and qs[i] < 0.05 else
             f"el clamp empeora {canal} como canal" if m <= -0.03 and qs[i] < 0.05 else
             f"el clamp no cambia {canal} como canal" if abs(m) < 0.015 else "intermedio")
        print(f"    H{i + 1}  auc_pres({k})  n {len(d):3d}  gana {int((d > 0).sum()):3d}/{len(d):<3d}"
              f"  mediana {m:+.3f}  media {d.mean():+.3f}  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}"
              + ("   [DESCRIPTIVO: n < 25]" if len(d) < 25 else ""))

    print("\nDescriptivo, sin p:")
    for k in CH:
        d = np.array([res[s]["clamp"][k + "_lvl"] - res[s]["base"][k + "_lvl"] for s in sorted(res)])
        p = float(wilcoxon(d).pvalue) if np.any(d) else 1.0
        print(f"    nivel de {k} en presentes, diferencia pareada: mediana {np.median(d):+.4f}  "
              f"media {d.mean():+.4f}  sube en {int((d > 0).sum())}/{len(d)}  (p sin corregir {p:.1e})")
    for s in ("person19_3", "group3_2", "uav2"):
        if s in res:
            print(f"    {s:12s} " + "  ".join(
                f"{k} {res[s]['base'][k]:.3f} -> {res[s]['clamp'][k]:.3f} (nivel "
                f"{res[s]['base'][k + '_lvl']:.3f} -> {res[s]['clamp'][k + '_lvl']:.3f})" for k in CH))
    for t in ("base", "clamp"):
        for k in CH:
            n = [s for s in res if not np.isfinite(res[s][t][k])]
            if n:
                print(f"    sin auc_pres en {ARMS[t]}/{k}: {len(n)} ({', '.join(sorted(n))})")


if __name__ == "__main__":
    main()
