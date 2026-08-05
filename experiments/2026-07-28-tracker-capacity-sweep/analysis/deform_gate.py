#!/usr/bin/env python3
"""Does a gate on the new channel decide better than the deployed band?

    analysis/deform_gate.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-la-puerta-sobre-el-canal-nuevo.md. Note 43 raised auc_pres from 0.781
to 0.862 by combining the cosine with box deformation, and said three times that an AUC is not a gate.
This is the translation: same percentile recipe, fit on UAV123, frozen on TLP.

The channel has to be deployable, so no per-sequence rank means -- z-scores with the calibration
set's mean and sd, applied unchanged to the evaluation set.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abstention import bal, r0  # noqa: E402
from deform_presence import MIN, load  # noqa: E402
from wingrid import holm  # noqa: E402

LO_P, HI_P = 10, 95  # the deployed recipe: 10th percentile of PRESENT, 95th of ABSENT


def channels(seqs: dict, stats: dict | None = None):
    """Per sequence: (present, conf, s_nuevo) on the frames where both signals exist. `stats` are
    the calibration set's (mean, sd) per channel; None means compute them here and return them."""
    keep = {}
    for seq, (conf, cos, df, pres, idx) in seqs.items():
        ok = np.isfinite(cos) & np.isfinite(df) & np.isfinite(conf)
        keep[seq] = (pres[ok], conf[ok], cos[ok], df[ok], idx[ok])
    if stats is None:
        stats = {k: (float(np.mean(v)), float(np.std(v)))
                 for k, v in (("cos", np.concatenate([v[2] for v in keep.values()])),
                              ("def", np.concatenate([v[3] for v in keep.values()])))}
    out = {}
    for seq, (pres, conf, cos, df, idx) in keep.items():
        z = ((cos - stats["cos"][0]) / stats["cos"][1]
             + (df - stats["def"][0]) / stats["def"][1])
        out[seq] = (pres, conf, z, idx)
    return out, stats


def fit_band(cols: list) -> tuple[float, float]:
    """The deployed recipe on the calibration set: 10th percentile over PRESENT frames, 95th over
    ABSENT ones. `cols` is a list of (present, value) arrays, one per sequence."""
    pr = np.concatenate([v[p] for p, v in cols])
    ab = np.concatenate([v[~p] for p, v in cols])
    return float(np.percentile(pr, LO_P)), float(np.percentile(ab, HI_P))


def per_sequence(chs: dict, b_conf, b_new) -> dict:
    out = {}
    for seq, (pres, conf, z, _) in chs.items():
        if pres.sum() < MIN or (~pres).sum() < MIN:
            continue
        out[seq] = {"R0": r0(pres, conf, *b_conf), "RN": r0(pres, z, *b_new)}
    return out


def self_check(ev: dict, fit: dict, b_conf) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit) == 33, len(fit)
    assert abs(b_conf[0] - 0.3964) < 5e-5 and abs(b_conf[1] - 0.7302) < 5e-5, b_conf
    x = np.array([1.0, 2.0, 3.0, 4.0])
    zx = (x - x.mean()) / x.std()
    assert abs(zx.mean()) < 1e-12 and abs(zx.std() - 1.0) < 1e-12
    p = np.array([True, True, False, False])
    got = bal(p, p, np.ones(4, bool))
    assert got["decidido"] == 1.0 and got["acc_bal"] == 1.0 and got["acc_abs"] == 1.0
    print(f"self-check ok: n = 27 y 33, banda de conf en UAV123 {b_conf[0]:.4f} / {b_conf[1]:.4f} "
          "como en la nota 33, z sintetico media 0 desviacion 1, bal() perfecto da 1.0.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    raw_fit = load([a.fit])
    ch_fit, stats = channels(raw_fit)
    ch_ev, _ = channels(load([a.eval]), stats)
    # conf's band is fit on EVERY answered frame -- that is the deployed band of note 33, and what
    # the pre-registration's self-check names. s_nuevo's can only be fit where its channel exists.
    b_conf = fit_band([(np.array(pres, bool), conf) for conf, _, _, pres, _ in raw_fit.values()])
    b_new = fit_band([(c[0], c[2]) for c in ch_fit.values()])
    if a.self_check:
        self_check(ch_ev, ch_fit, b_conf)

    print(f"\nAjustado en {Path(a.fit).name}, congelado sobre {Path(a.eval).name}. Los dos canales "
          "sobre los mismos fotogramas\n(caja, conf y deformacion definidas): sin 30 cajas previas "
          "no hay canal y el fotograma no entra en ninguna regla.")
    print(f"\n    z de conf_cos: media {stats['cos'][0]:+.4f} desviacion {stats['cos'][1]:.4f} | "
          f"z de deform: media {stats['def'][0]:+.4f} desviacion {stats['def'][1]:.4f}")
    print(f"    banda de conf     tau_lo {b_conf[0]:+.4f}  tau_hi {b_conf[1]:+.4f}")
    print(f"    banda de s_nuevo  tau_lo {b_new[0]:+.4f}  tau_hi {b_new[1]:+.4f}")

    per_ev, per_fit = per_sequence(ch_ev, b_conf, b_new), per_sequence(ch_fit, b_conf, b_new)
    print(f"\n    {'conjunto':18s} {'regla':6s} {'n':>4s} {'decidido':>10s} {'acc_bal':>9s} "
          f"{'acc_abs':>9s} {'sin acc_bal':>12s}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        for rule in ("R0", "RN"):
            v = [r[rule] for r in per.values()]
            print(f"    {label:18s} {rule:6s} {len(v):4d} "
                  + " ".join(f"{np.nanmedian([x[k] for x in v]):>{w}.3f}"
                             for k, w in (("decidido", 10), ("acc_bal", 9), ("acc_abs", 9)))
                  + f"{sum(1 for x in v if not np.isfinite(x['acc_bal'])):13d}")

    pairs, ns = [], []
    for k in ("acc_bal", "decidido"):
        d = np.array([r["RN"][k] - r["R0"][k] for r in per_ev.values()
                      if np.isfinite(r["RN"][k]) and np.isfinite(r["R0"][k])])
        pairs.append(d)
        ns.append(len(d))
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for d in pairs]
    qs = holm(ps)

    cov = (np.nanmedian([r["RN"]["decidido"] for r in per_ev.values()])
           - np.nanmedian([r["R0"]["decidido"] for r in per_ev.values()]))
    m, wins = float(np.median(pairs[0])), int((pairs[0] > 0).sum())
    if m >= 0.05 and wins >= 19 and qs[0] < 0.05 and cov >= -0.02:
        v = "la puerta nueva compra"
    elif m <= -0.05:
        v = "la puerta nueva es peor"
    elif abs(m) < 0.02:
        v = "deciden igual de bien"
    else:
        v = "intermedio"
    print("\nFamilia Holm de 2 (Z1, Z2), solo sobre TLP")
    print(f"    Z1  acc_bal(RN) - acc_bal(R0)   n {ns[0]:3d}  gana {wins:3d}/{ns[0]:<3d}  "
          f"mediana {m:+.3f}  p {ps[0]:.1e}  p Holm {qs[0]:.1e}  {v}")
    print(f"        (condicion de cobertura: decidido mediano de RN menos el de R0 = {cov:+.3f}, "
          f"{'cumple' if cov >= -0.02 else 'NO cumple'} el >= -0.02)")
    m2 = float(np.median(pairs[1]))
    print(f"    Z2  decidido(RN) - decidido(R0) n {ns[1]:3d}  "
          f"gana {int((pairs[1] > 0).sum()):3d}/{ns[1]:<3d}  mediana {m2:+.3f}  p {ps[1]:.1e}  "
          f"p Holm {qs[1]:.1e}  descriptivo")

    short = sorted(set(ch_ev) - set(per_ev))
    if short:
        print(f"    fuera de los minimos de {MIN}: {', '.join(short)}")
    nan = sorted(s for s, r in per_ev.items() if not np.isfinite(r["RN"]["acc_bal"])
                 or not np.isfinite(r["R0"]["acc_bal"]))
    if nan:
        print(f"    sin acc_bal en alguna regla: {', '.join(nan)}")

    best = max((r["RN"]["acc_bal"] - r["R0"]["acc_bal"], s) for s, r in per_ev.items()
               if np.isfinite(r["RN"]["acc_bal"]) and np.isfinite(r["R0"]["acc_bal"]))[1]
    pres, conf, z, idx = ch_ev[best]
    print(f"\nPara la verificacion visual del §6: {best} "
          f"(acc_bal RN {per_ev[best]['RN']['acc_bal']:.3f} contra R0 "
          f"{per_ev[best]['R0']['acc_bal']:.3f})")
    ab = ~pres & (z < b_new[0]) & ~(conf < b_conf[0])      # RN calls absent, R0 does not
    pr = pres & (z > b_new[1])
    for tag, mask, key in (("ausente que RN acierta y R0 no", ab, -z), ("presente que RN acierta", pr, z)):
        if not mask.any():
            print(f"    {tag}: ninguno")
            continue
        k = int(np.argmax(np.where(mask, key, -np.inf)))
        print(f"    {tag}: fotograma {int(idx[k])}, s_nuevo {z[k]:+.3f}, conf {conf[k]:.3f}")


if __name__ == "__main__":
    main()
