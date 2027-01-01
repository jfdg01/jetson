#!/usr/bin/env python3
"""Does the note-44 gate survive on the other arm?

    analysis/gate_arm_s.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-la-puerta-en-el-otro-brazo.md. Note 44 found +0.092 of balanced
accuracy for the new gate on asym_b and lost the verdict to Holm at q = 9.3e-02. The n cannot grow --
those 27 TLP sequences are the only ones with absent frames, and the 33 UAV123 ones likewise -- so
the only replication left is the arm, which is already committed and never looked at.

asym_s is asym_b with the window geometry changed and nothing else, so this is a robustness check,
not an independent sample. Rule 3 of the pre-registration: the two arms are never pooled.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deform_presence  # noqa: E402
from deform_gate import channels, fit_band, per_sequence  # noqa: E402
from deform_presence import MIN  # noqa: E402
from wingrid import holm  # noqa: E402


def load_arm(d: str, arm: str) -> dict:
    """deform_presence.sequence() filters on its module-global ARM; set it rather than edit the
    module (rule 6 of the pre-registration: no previous module is touched)."""
    old, deform_presence.ARM = deform_presence.ARM, arm
    try:
        return deform_presence.load([d])
    finally:
        deform_presence.ARM = old


def run(fit_dir: str, eval_dir: str, arm: str, fit_arm: str = "asym_b"):
    """Note 44's pipeline, calibrated on `fit_arm` and frozen onto `arm`. §1b of the
    pre-registration: asym_s exists only in the TLP set, so its constants come from asym_b."""
    raw_fit = load_arm(fit_dir, fit_arm)
    ch_fit, stats = channels(raw_fit)
    ch_ev, _ = channels(load_arm(eval_dir, arm), stats)
    b_conf = fit_band([(np.array(p, bool), c) for c, _, _, p, _ in raw_fit.values()])
    b_new = fit_band([(c[0], c[2]) for c in ch_fit.values()])
    return {"ev": per_sequence(ch_ev, b_conf, b_new),
            "fit": per_sequence(ch_fit, b_conf, b_new),
            "ch_ev": ch_ev, "b_conf": b_conf, "b_new": b_new, "stats": stats,
            "n_ev": len(ch_ev), "n_fit": len(ch_fit)}


def gains(per: dict) -> tuple[list, np.ndarray]:
    """Per-sequence acc_bal(RN) - acc_bal(R0), and the names, dropping the pairs that do not exist."""
    ks = [s for s, r in per.items()
          if np.isfinite(r["RN"]["acc_bal"]) and np.isfinite(r["R0"]["acc_bal"])]
    return ks, np.array([per[s]["RN"]["acc_bal"] - per[s]["R0"]["acc_bal"] for s in ks])


def absent_frac(ch_ev: dict, ks: list) -> np.ndarray:
    return np.array([float((~ch_ev[s][0]).mean()) for s in ks])


def self_check(res_s: dict, res_b: dict) -> None:
    assert res_s["n_ev"] == 27 and res_s["n_fit"] == 33, (res_s["n_ev"], res_s["n_fit"])
    b = res_b["b_conf"]
    assert abs(b[0] - 0.3964) < 5e-5 and abs(b[1] - 0.7302) < 5e-5, b
    ks, g = gains(res_b["ev"])
    assert len(g) == 26 and abs(float(np.median(g)) - 0.092) < 5e-4, (len(g), np.median(g))
    assert int((g > 0).sum()) == 19, int((g > 0).sum())
    x = np.arange(6.0)
    assert abs(spearmanr(x, x).statistic - 1.0) < 1e-12
    assert abs(spearmanr(x, -x).statistic + 1.0) < 1e-12
    print("self-check ok: n = 27 y 33 en asym_s; con asym_b la banda sale 0.3964 / 0.7302 y W1 "
          "reproduce la nota 44 (n 26, mediana +0.092, gana 19), Spearman sintetico +-1.0.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = {arm: run(a.fit, a.eval, arm) for arm in ("asym_s", "asym_b")}
    if a.self_check:
        self_check(res["asym_s"], res["asym_b"])

    st = res["asym_s"]["stats"]
    print(f"\nasym_s sobre {Path(a.eval).name}, con las constantes de asym_b en {Path(a.fit).name} "
          "congeladas (§1b del pre-registro).")
    print(f"    z de conf_cos: media {st['cos'][0]:+.4f} desviacion {st['cos'][1]:.4f} | "
          f"z de deform: media {st['def'][0]:+.4f} desviacion {st['def'][1]:.4f}")
    for arm in ("asym_s",):
        print(f"    banda {arm}: conf {res[arm]['b_conf'][0]:+.4f} / {res[arm]['b_conf'][1]:+.4f}"
              f"   s_nuevo {res[arm]['b_new'][0]:+.4f} / {res[arm]['b_new'][1]:+.4f}")

    print(f"\n    {'brazo':8s} {'conjunto':18s} {'regla':6s} {'n':>4s} {'decidido':>10s} "
          f"{'acc_bal':>9s} {'acc_abs':>9s} {'sin acc_bal':>12s}")
    for arm in ("asym_s", "asym_b"):
        for label, key in ((Path(a.eval).name, "ev"), (Path(a.fit).name, "fit")):
            for rule in ("R0", "RN"):
                v = [r[rule] for r in res[arm][key].values()]
                print(f"    {arm:8s} {label:18s} {rule:6s} {len(v):4d} "
                      + " ".join(f"{np.nanmedian([x[k] for x in v]):>{w}.3f}"
                                 for k, w in (("decidido", 10), ("acc_bal", 9), ("acc_abs", 9)))
                      + f"{sum(1 for x in v if not np.isfinite(x['acc_bal'])):13d}")

    ks, g = gains(res["asym_s"]["ev"])
    frac = absent_frac(res["asym_s"]["ch_ev"], ks)
    rho = spearmanr(g, frac)
    p1 = float(wilcoxon(g).pvalue) if len(g) and np.any(g) else 1.0
    qs = holm([p1, float(rho.pvalue)])

    cov = (np.nanmedian([r["RN"]["decidido"] for r in res["asym_s"]["ev"].values()])
           - np.nanmedian([r["R0"]["decidido"] for r in res["asym_s"]["ev"].values()]))
    m, wins = float(np.median(g)), int((g > 0).sum())
    if m >= 0.05 and wins >= 19 and qs[0] < 0.05 and cov >= -0.02:
        v = "la puerta nueva aguanta en el otro brazo"
    elif m <= -0.05:
        v = "no aguanta"
    elif abs(m) < 0.02:
        v = "el brazo la anula"
    else:
        v = "intermedio, igual que en asym_b"
    print("\nFamilia Holm de 2 (W1, W2), solo sobre TLP")
    print(f"    W1  acc_bal(RN) - acc_bal(R0) en asym_s   n {len(g):3d}  gana {wins:3d}/{len(g):<3d} "
          f" mediana {m:+.3f}  p {p1:.1e}  p Holm {qs[0]:.1e}  {v}")
    print(f"        (cobertura: decidido mediano de RN menos el de R0 = {cov:+.3f}, "
          f"{'cumple' if cov >= -0.02 else 'NO cumple'} el >= -0.02)")
    print(f"    W2  rho(ganancia, fraccion de ausentes)   n {len(g):3d}  "
          f"rho {rho.statistic:+.3f}  p {float(rho.pvalue):.1e}  p Holm {qs[1]:.1e}  descriptivo")
    ksb, gb = gains(res["asym_b"]["ev"])
    rb = spearmanr(gb, absent_frac(res["asym_b"]["ch_ev"], ksb))
    print(f"        el mismo rho en asym_b, post hoc por construccion y fuera de la familia: "
          f"{rb.statistic:+.3f} (p {float(rb.pvalue):.1e}, n {len(gb)})")

    for arm in ("asym_s", "asym_b"):
        nan = sorted(s for s, r in res[arm]["ev"].items()
                     if not np.isfinite(r["RN"]["acc_bal"]) or not np.isfinite(r["R0"]["acc_bal"]))
        short = sorted(set(res[arm]["ch_ev"]) - set(res[arm]["ev"]))
        if nan or short:
            print(f"    {arm}: sin acc_bal {nan or 'ninguna'}, fuera de los minimos de {MIN} "
                  f"{short or 'ninguna'}")

    order = sorted(zip(g, ks), reverse=True)
    print("\nPara la verificacion visual del §6 (asym_s), las dos secuencias donde RN mas gana:")
    for gain, seq in order[:2]:
        pres, conf, z, idx = res["asym_s"]["ch_ev"][seq]
        bc, bn = res["asym_s"]["b_conf"], res["asym_s"]["b_new"]
        print(f"    {seq} (ganancia {gain:+.3f})")
        ab = ~pres & (z < bn[0]) & ~(conf < bc[0])
        pr = pres & (z > bn[1])
        for tag, mask, key in (("ausente que RN acierta y R0 no", ab, -z),
                               ("presente que RN acierta", pr, z)):
            if not mask.any():
                print(f"        {tag}: ninguno")
                continue
            k = int(np.argmax(np.where(mask, key, -np.inf)))
            print(f"        {tag}: fotograma {int(idx[k])}, s_nuevo {z[k]:+.3f}, conf {conf[k]:.3f}")


if __name__ == "__main__":
    main()
