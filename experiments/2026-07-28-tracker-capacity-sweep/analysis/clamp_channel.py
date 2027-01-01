#!/usr/bin/env python3
"""Does the box clamp cost the presence channel what it buys the control law?

    analysis/clamp_channel.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check

Pre-registered in notes/PREREG-el-clamp-contra-el-canal-de-presencia.md. Note 51 measured that the
clamp cuts the absent-frame tail of `g_sig` (global max +7.522 to +2.796). If that tail was signal,
cutting it has to show up as a worse channel -- and this is threshold-free ROC, so nothing is fitted
and no split is needed, which matters because `asym_clamp` only exists on UAV123.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from clamp_eval import g_sig, rows_of, sides  # noqa: E402
from deform_presence import auc_pres  # noqa: E402
from wingrid import holm  # noqa: E402

ARMS = {"clamp": "asym_clamp", "base": "asym_b"}


def channels(d: Path, arm: str, seq: str) -> dict:
    """Sign convention of note 31: more deformation means more absence, so the channel fed to
    auc_pres is negated -- an AUC above 0.5 then means the channel informs about PRESENCE."""
    gt = data.boxes(seq)
    pres = np.array([g is not None for g in gt])
    g = g_sig(sides(rows_of(d, arm, seq), len(gt)))
    return {"g_sig": auc_pres(pres, -g), "deform": auc_pres(pres, -np.abs(g))}


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    dirs = {"clamp": cd, "base": bd}
    out = {}
    for p in sorted(cd.glob("asym_clamp__*.json")):
        seq = p.name.split("__")[1][:-5]
        if not (bd / f"asym_b__{seq}.json").exists():
            continue
        out[seq] = {t: channels(dirs[t], ARMS[t], seq) for t in ARMS}
    return out


def self_check(res: dict, base_dir: str) -> None:
    pres = np.array([True] * 10 + [False] * 10)
    assert auc_pres(pres, np.arange(20.0)[::-1]) == 1.0
    assert auc_pres(pres, np.zeros(20)) == 0.5
    # same arm against itself: recomputing the base channel must land on the stored value exactly
    d = [channels(Path(base_dir), "asym_b", s)["g_sig"] for s in list(res)[:5]]
    e = [res[s]["base"]["g_sig"] for s in list(res)[:5]]
    assert all((np.isnan(x) and np.isnan(y)) or x == y for x, y in zip(d, e)), (d, e)
    from clamp_eval import build as bev
    m = float(np.median([v["base"]["mean_iou"] for v in bev("raw/asym-clamp33", base_dir).values()]))
    assert abs(m - 0.645) < 5e-4, m
    print(f"self-check ok: auc_pres da 1.0 con separacion perfecta y 0.5 con canal constante, el "
          f"mismo brazo contra si mismo da diferencia cero, y mean_iou mediano de asym_b sale "
          f"{m:.3f} como en la nota 51.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = build(a.clamp, a.base)
    if a.self_check:
        self_check(res, a.base)

    print(f"\nauc_pres por secuencia, sin bandas y sin ajuste, sobre las {len(res)} secuencias "
          "pareadas de UAV123. Por encima de 0.5 el canal informa de presencia.")
    print(f"\n    {'brazo':8s} {'canal':8s} {'n':>4s} {'auc_pres mediano':>18s}")
    for t in ("base", "clamp"):
        for k in ("g_sig", "deform"):
            v = [res[s][t][k] for s in res if np.isfinite(res[s][t][k])]
            print(f"    {ARMS[t]:8s} {k:8s} {len(v):4d} {np.median(v):18.3f}")

    print("\nFamilia Holm de 2 (G1, G2)")
    pairs = []
    for k in ("g_sig", "deform"):
        ks = [s for s in sorted(res)
              if np.isfinite(res[s]["clamp"][k]) and np.isfinite(res[s]["base"][k])]
        pairs.append((ks, np.array([res[s]["clamp"][k] - res[s]["base"][k] for s in ks])))
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for _, d in pairs]
    qs = holm(ps)
    for i, (k, canal) in enumerate((("g_sig", "la deformacion con signo"),
                                    ("deform", "la deformacion absoluta"))):
        ks, d = pairs[i]
        m = float(np.median(d))
        v = (f"el clamp cuesta canal en {canal}" if m <= -0.03 and qs[i] < 0.05 else
             f"el clamp compra canal en {canal}" if m >= 0.03 and qs[i] < 0.05 else
             f"el clamp no cambia el canal en {canal}" if abs(m) < 0.015 else "intermedio")
        print(f"    G{i + 1}  auc_pres({k})  n {len(d):3d}  gana {int((d > 0).sum()):3d}/{len(d):<3d}"
              f"  mediana {m:+.3f}  media {d.mean():+.3f}  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}"
              + ("   [DESCRIPTIVO: n < 25]" if len(d) < 25 else ""))

    print("\nDescriptivo, sin p:")
    for s in ("person19_3", "group3_2", "uav2"):
        if s in res:
            print(f"    {s:12s} g_sig base {res[s]['base']['g_sig']:.3f} -> clamp "
                  f"{res[s]['clamp']['g_sig']:.3f} | deform base {res[s]['base']['deform']:.3f} -> "
                  f"clamp {res[s]['clamp']['deform']:.3f}")
    for t in ("base", "clamp"):
        for k in ("g_sig", "deform"):
            n = [s for s in res if not np.isfinite(res[s][t][k])]
            if n:
                print(f"    sin auc_pres en {ARMS[t]}/{k}: {len(n)} ({', '.join(sorted(n))})")


if __name__ == "__main__":
    main()
