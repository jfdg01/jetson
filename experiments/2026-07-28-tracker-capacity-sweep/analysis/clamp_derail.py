#!/usr/bin/env python3
"""When the clamp derails a frame, does the model's own channel say so?

    analysis/clamp_derail.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check

Pre-registered in notes/PREREG-ve-el-canal-el-descarrilamiento.md. Note 53 ends with an unmeasured
recommendation -- "if the clamp ships, it ships with a derailment safeguard, and the channels for it
still work" -- resting on one descriptive. This asks it directly, per frame.

A frame is DERAILED when the clamped arm has lost the target (IoU < 0.1) on a frame the FREE arm
solves (IoU >= 0.5). That second condition is what makes the label specific to the clamp instead of
a synonym for "hard frame". Frames in between are dropped, declared before running.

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
from render_overlay import iou  # noqa: E402
from wingrid import holm  # noqa: E402

CH = ("conf_cos", "conf")
LOST, OK = 0.1, 0.5


def ious(rows: dict, gt: list) -> np.ndarray:
    """IoU against GT per frame, NaN where GT is absent, 0.0 where the arm answered nothing."""
    out = np.full(len(gt), np.nan)
    for i, g in enumerate(gt):
        if g is not None:
            b = rows.get(i, {}).get("box")
            out[i] = 0.0 if b is None else iou(g, b)
    return out


def labels(ic: np.ndarray, ib: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(healthy, derailed) masks. Everything else -- the middle band -- belongs to neither."""
    ok = np.isfinite(ic) & np.isfinite(ib)
    return ok & (ic >= OK), ok & (ic < LOST) & (ib >= OK)


def per_seq(cd: Path, bd: Path, seq: str) -> dict:
    gt = data.boxes(seq)
    rc, rb = rows_of(cd, "asym_clamp", seq), rows_of(bd, "asym_b", seq)
    ic, ib = ious(rc, gt), ious(rb, gt)
    good, bad = labels(ic, ib)
    other = int((np.isfinite(ic) & np.isfinite(ib) & (ib < LOST) & (ic >= OK)).sum())
    out = {"n_ok": int(good.sum()), "n_bad": int(bad.sum()), "n_inv": other,
           "iou_base": float(np.nanmean(np.nan_to_num(ib, nan=np.nan)[np.isfinite(ib)]))}
    sub = good | bad
    for k in CH:
        v = np.array([rc.get(i, {}).get(k, np.nan) for i in range(len(gt))], float)
        # auc_pres wants "present" as the positive class; here the positive class is a healthy frame,
        # so a channel above 0.5 means it is HIGH when the clamped arm still has the target.
        out[k] = auc_pres(good[sub], v[sub])
        for tag, m in (("_ok", good), ("_bad", bad)):
            w = v[m & np.isfinite(v)]  # a labelled frame can still lack the channel row
            out[k + tag] = float(np.median(w)) if w.size else np.nan
    return out


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    out = {}
    for p in sorted(cd.glob("asym_clamp__*.json")):
        seq = p.name.split("__")[1][:-5]
        if (bd / f"asym_b__{seq}.json").exists():
            out[seq] = per_seq(cd, bd, seq)
    return out


def self_check(res: dict) -> None:
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1.0
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0
    # 10x10 and 10x10 sharing a 5x10 strip: 50 / (100 + 100 - 50)
    assert abs(iou([0, 0, 10, 10], [5, 0, 15, 10]) - 50 / 150) < 1e-9
    ic = np.array([0.9, 0.05, 0.05, 0.3, np.nan])
    ib = np.array([0.9, 0.80, 0.20, 0.9, 0.9])
    good, bad = labels(ic, ib)
    assert list(good) == [True, False, False, False, False], good
    assert list(bad) == [False, True, False, False, False], bad  # 0.05/0.20 and 0.3 both dropped
    m = float(np.median([res[s]["iou_base"] for s in res]))
    assert abs(m - 0.645) < 0.005, m
    print(f"self-check ok: iou da 1.0, 0.0 y 50/150 en los tres casos a mano, la etiqueta descarta "
          f"la banda intermedia, y mean_iou mediano de asym_b sale {m:.3f} como en la nota 51.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = build(a.clamp, a.base)
    if a.self_check:
        self_check(res)

    tot_ok = sum(res[s]["n_ok"] for s in res)
    tot_bad = sum(res[s]["n_bad"] for s in res)
    tot_inv = sum(res[s]["n_inv"] for s in res)
    print(f"\nFotogramas etiquetados sobre las {len(res)} secuencias pareadas: {tot_ok} sanos, "
          f"{tot_bad} descarrilados por el clamp, {tot_inv} al reves (falla el libre, acierta el "
          "acotado). Banda intermedia descartada.")

    print("\nFamilia Holm de 2 (D1, D2), una muestra contra 0.5")
    ks = {k: [s for s in sorted(res) if np.isfinite(res[s][k])] for k in CH}
    ps, vals = [], {}
    for k in CH:
        v = np.array([res[s][k] for s in ks[k]])
        vals[k] = v
        ps.append(float(wilcoxon(v - 0.5).pvalue) if len(v) and np.any(v != 0.5) else 1.0)
    qs = holm(ps)
    for i, (k, canal) in enumerate(((CH[0], "el coseno"), (CH[1], "el pico"))):
        v = vals[k]
        m = float(np.median(v)) if len(v) else float("nan")
        d = (f"{canal} ve el descarrilamiento" if m >= 0.70 and qs[i] < 0.05 else
             f"{canal} no ve el descarrilamiento" if m <= 0.55 else
             f"{canal} lo ve a medias")
        print(f"    D{i + 1}  auc({k}) sano contra descarrilado  n {len(v):3d}  mediana {m:.3f}  "
              f"p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {d}"
              + ("   [DESCRIPTIVO: n < 25]" if len(v) < 25 else ""))

    print("\nDescriptivo, sin p:")
    for k in CH:
        o = [res[s][k + "_ok"] for s in ks[k]]
        b = [res[s][k + "_bad"] for s in ks[k]]
        print(f"    nivel mediano de {k}: sano {np.median(o):.3f}  descarrilado {np.median(b):.3f}")
    print(f"    {'secuencia':13s} {'sanos':>6s} {'desc':>5s} " + " ".join(f"{k:>9s}" for k in CH))
    for s in sorted(res, key=lambda q: -res[q]["n_bad"])[:8]:
        print(f"    {s:13s} {res[s]['n_ok']:6d} {res[s]['n_bad']:5d} "
              + " ".join(f"{res[s][k]:9.3f}" for k in CH))
    out = [s for s in sorted(res) if s not in ks[CH[0]]]
    print(f"    fuera por el minimo 5+5 en conf_cos: {len(out)}"
          + (f" ({', '.join(out)})" if 0 < len(out) <= 8 else ""))


if __name__ == "__main__":
    main()
