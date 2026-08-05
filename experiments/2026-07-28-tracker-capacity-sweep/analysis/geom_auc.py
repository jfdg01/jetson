#!/usr/bin/env python3
"""Does the geometric channel fail to inform, or does the band recipe fail to use it?

    analysis/geom_auc.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-informa-el-canal-o-falla-la-receta.md. Notes 46 and 47 both measured
the channel wrapped in the 10/95 percentile band. AUC has no thresholds, so it separates the
question about the channel from the question about the recipe.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deform_presence import MIN  # noqa: E402
from gate_ablation import split_channels  # noqa: E402
from gate_arm_s import load_arm  # noqa: E402
from presence import roc_auc  # noqa: E402
from signed_geom import add_signed, load_signed  # noqa: E402
from wingrid import holm  # noqa: E402

CH = ("conf", "conf_cos", "deform", "g_sig")


def aucs(fit_dir: str, eval_dir: str, arm: str) -> dict:
    """AUC of presence per sequence, on the exact frames of notes 46 and 47."""
    ch, st = split_channels(load_arm(fit_dir, "asym_b"))
    _, st_g = add_signed(ch, load_signed(fit_dir, "asym_b"), None)
    ev, _ = split_channels(load_arm(eval_dir, arm), st)
    ev, _ = add_signed(ev, load_signed(eval_dir, arm), st_g)
    out = {}
    for seq, c in ev.items():
        if c["pres"].sum() < MIN or (~c["pres"]).sum() < MIN:
            continue
        # RC and RD are affine in conf_cos and deform, so their AUC is the channel's.
        out[seq] = {k: float(roc_auc(c["pres"], v)) for k, v in
                    (("conf", c["R0"]), ("conf_cos", c["RC"]),
                     ("deform", c["RD"]), ("g_sig", c["g_sig"]))}
    return out


def info(per: dict, k: str) -> np.ndarray:
    """abs(auc - 0.5): how much the channel informs, regardless of orientation."""
    return np.array([abs(v[k] - 0.5) for v in per.values()])


def self_check(per: dict) -> None:
    for k, want in (("conf", 0.663), ("conf_cos", 0.781)):
        got = float(np.median([v[k] for v in per.values()]))
        assert abs(got - want) < 0.02, f"auc({k}) mediano {got:.3f}, la nota 31 §6 decia {want}"
    p = np.array([True] * 5 + [False] * 5)
    v = np.arange(10.0)[::-1]
    assert roc_auc(p, v) == 1.0 and roc_auc(p, -v) == 0.0
    assert len(info(per, "g_sig")) == len(info(per, "deform")) == len(per)
    print(f"self-check ok: auc mediano de conf y conf_cos dentro de 0.02 de los 0.663 y 0.781 de la "
          f"nota 31, roc_auc sintetico 1.0 y 0.0, y las dos columnas sobre las mismas {len(per)}.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    cells = [("asym_b", a.eval), ("asym_s", a.eval), ("asym_b", a.fit)]
    res = {(arm, d): aucs(a.fit, d, arm) for arm, d in cells}
    per = res[("asym_b", a.eval)]
    if a.self_check:
        self_check(per)

    print("\nAUC de presencia por secuencia, sin umbrales ni abstencion, sobre los mismos "
          "fotogramas de las notas 46 y 47. Mediana por columna; 0.5 es no informar y "
          "0.3 informa tanto como 0.7.")
    print(f"\n    {'brazo':8s} {'conjunto':18s} {'n':>4s} "
          + " ".join(f"{c:>10s}" for c in CH) + f"{'g_sig < 0.5':>13s}")
    for arm, d in cells:
        p = res[(arm, d)]
        lo = sum(1 for v in p.values() if v["g_sig"] < 0.5)
        print(f"    {arm:8s} {Path(d).name:18s} {len(p):4d} "
              + " ".join(f"{np.median([v[c] for v in p.values()]):>10.3f}" for c in CH)
              + f"{lo:9d}/{len(p):<3d}")

    g, dfm = info(per, "g_sig"), info(per, "deform")
    pairs = [g - dfm, g]
    ps = [float(wilcoxon(x).pvalue) if np.any(x) else 1.0 for x in pairs]
    qs = holm(ps)

    print("\nFamilia Holm de 2 (X1, X2), solo sobre TLP asym_b. Las dos sobre abs(auc - 0.5), o sea "
          "sobre cuanto informa el canal, no sobre su orientacion.")
    m1 = float(np.median(pairs[0]))
    if m1 >= 0.03 and qs[0] < 0.05:
        v1 = "el signo si informa mas que el valor absoluto"
    elif m1 <= -0.03 and qs[0] < 0.05:
        v1 = "el valor absoluto informa mas"
    elif abs(m1) < 0.015:
        v1 = "da igual el signo"
    else:
        v1 = "intermedio"
    print(f"    X1  abs(auc(g_sig)-0.5) - abs(auc(deform)-0.5)  n {len(pairs[0]):3d}  "
          f"mediana {m1:+.3f}  p {ps[0]:.1e}  p Holm {qs[0]:.1e}  {v1}")

    m2 = float(np.median(pairs[1]))
    v2 = ("el canal con signo informa" if m2 >= 0.05 and qs[1] < 0.05
          else "no se puede afirmar que informe")
    print(f"    X2  abs(auc(g_sig)-0.5) contra 0                n {len(pairs[1]):3d}  "
          f"mediana {m2:+.3f}  p {ps[1]:.1e}  p Holm {qs[1]:.1e}  {v2}")

    print(f"\n    Descriptivo: abs(auc-0.5) mediano por canal en TLP asym_b — "
          + ", ".join(f"{c} {float(np.median(info(per, c))):.3f}" for c in CH))
    lo = sorted(s for s, v in per.items() if v["g_sig"] < 0.5)
    print(f"    Secuencias con auc(g_sig) < 0.5 ({len(lo)} de {len(per)}): {', '.join(lo)}")


if __name__ == "__main__":
    main()
