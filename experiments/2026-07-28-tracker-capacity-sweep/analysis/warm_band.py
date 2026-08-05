#!/usr/bin/env python3
"""Can the whole band be calibrated in the clip's warm window, without labels?

    analysis/warm_band.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-la-banda-sin-etiquetas.md. Note 49 re-centred the channel under a
global band and lost. This fixes the band itself per sequence -- and the constraint the arc never
wrote down decides the design: in flight nobody labels the warm frames, so a per-sequence band can
only be percentiles of the warm window with no classes. A supervised per-sequence band would be an
oracle.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abstention import r0  # noqa: E402
from deform_presence import MIN  # noqa: E402
from gate_arm_s import load_arm  # noqa: E402
from gate_ablation import bands as bands4, split_channels  # noqa: E402
from warm_offset import K, contrast, warm  # noqa: E402
from wingrid import holm  # noqa: E402

QLO, QHI = 10, 90
BASE = ("R0", "RC", "RD")
NEW = {"RCq": "RC", "RDq": "RD"}
RULES = BASE + tuple(NEW)


def per_bands(ch_all: dict, glob: dict | None = None) -> dict:
    """One band per sequence from the first K answered frames, with no class labels: percentile QLO
    and QHI of the channel itself. glob substitutes the global band, which is the self-check's
    control."""
    out = {}
    for seq, c in ch_all.items():
        if len(c["pres"]) <= K:
            continue
        out[seq] = {k: (glob[src] if glob else
                        (float(np.percentile(c[src][:K], QLO)),
                         float(np.percentile(c[src][:K], QHI))))
                    for k, src in NEW.items()}
    return out


def score(ch_ev: dict, b: dict, pb: dict) -> dict:
    out = {}
    for seq, c in ch_ev.items():
        if c["pres"].sum() < MIN or (~c["pres"]).sum() < MIN:
            continue
        r = {k: r0(c["pres"], c[k], *b[k]) for k in BASE}
        r.update({k: r0(c["pres"], c[src], *pb[seq][k]) for k, src in NEW.items()})
        out[seq] = r
    return out


def build(fit_dir: str, eval_dir: str, arm: str, glob_band: bool = False):
    fit_raw = load_arm(fit_dir, "asym_b")
    ch_fit_all, stats = split_channels(fit_raw)
    ch_ev_all, _ = split_channels(load_arm(eval_dir, arm), stats)
    anchor = bands4(ch_fit_all, fit_raw)["R0"]
    ch_fit, _, _ = warm(ch_fit_all)
    ch_ev, cal, short = warm(ch_ev_all)
    b = {"R0": anchor}
    for k in ("RC", "RD"):
        pr = np.concatenate([c[k][c["pres"]] for c in ch_fit.values()])
        ab = np.concatenate([c[k][~c["pres"]] for c in ch_fit.values()])
        b[k] = (float(np.percentile(pr, 10)), float(np.percentile(ab, 95)))
    pb_ev = per_bands(ch_ev_all, b if glob_band else None)
    pb_fit = per_bands(ch_fit_all, b if glob_band else None)
    return {"ev": score(ch_ev, b, pb_ev), "fit": score(ch_fit, b, pb_fit),
            "cal": cal, "short": short, "b": b, "pb": pb_ev, "n_all": len(ch_ev_all)}


def self_check(res: dict, fit_dir: str, eval_dir: str) -> None:
    b = res["asym_b"]["b"]
    assert abs(b["R0"][0] - 0.3964) < 5e-5 and abs(b["R0"][1] - 0.7302) < 5e-5, b["R0"]
    per = res["asym_b"]["ev"]
    for k, acc, dec in (("RC", 0.753, 0.335), ("RD", 0.741, 0.253)):
        got = (float(np.nanmedian([r[k]["acc_bal"] for r in per.values()])),
               float(np.nanmedian([r[k]["decidido"] for r in per.values()])))
        assert abs(got[0] - acc) < 5e-4 and abs(got[1] - dec) < 5e-4, (k, got)
    g = build(fit_dir, eval_dir, "asym_b", glob_band=True)["ev"]
    for seq, r in g.items():
        for k, src in NEW.items():
            a, e = r[k]["acc_bal"], r[src]["acc_bal"]
            assert (np.isnan(a) and np.isnan(e)) or abs(a - e) < 1e-12, (seq, k, a, e)
    u = np.linspace(0.0, 1.0, K)
    synth = {"x": {"pres": np.ones(K + 5, bool), "idx": np.arange(K + 5),
                   "RC": np.concatenate([u, np.zeros(5)]),
                   "RD": np.concatenate([u, np.zeros(5)])}}
    q = per_bands(synth)["x"]["RCq"]
    assert abs(q[0] - 0.1) < 0.02 and abs(q[1] - 0.9) < 0.02, q
    print(f"self-check ok: banda de conf {b['R0'][0]:.4f} / {b['R0'][1]:.4f}, RC 0.753/0.335 y RD "
          f"0.741/0.253 reproducen la nota 49, con la banda global sustituida las reglas por "
          f"secuencia coinciden con las suyas en las {len(g)} secuencias, y los percentiles de un "
          "canal uniforme salen 0.1 y 0.9.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = {arm: build(a.fit, a.eval, arm) for arm in ("asym_b", "asym_s")}
    if a.self_check:
        self_check(res, a.fit, a.eval)

    print(f"\nCinco reglas sobre los fotogramas posteriores a los K={K} primeros contestados. RCq y "
          f"RDq llevan banda propia de cada secuencia: percentiles {QLO} y {QHI} del canal sobre esos "
          "K, sin etiquetas. RC, RD y R0 llevan la banda global de siempre.")
    b = res["asym_b"]["b"]
    print("    umbrales globales: " + "  ".join(f"{k} {b[k][0]:+.3f}/{b[k][1]:+.3f}" for k in BASE))

    print(f"\n    {'brazo':8s} {'conjunto':18s} {'regla':6s} {'n':>4s} {'decidido':>10s} "
          f"{'acc_bal':>9s} {'acc_abs':>9s} {'sin acc_bal':>12s}")
    for arm, key, label in (("asym_b", "ev", Path(a.eval).name),
                            ("asym_s", "ev", Path(a.eval).name),
                            ("asym_b", "fit", Path(a.fit).name)):
        for rule in RULES:
            v = [r[rule] for r in res[arm][key].values()]
            print(f"    {arm:8s} {label:18s} {rule:6s} {len(v):4d} "
                  + " ".join(f"{np.nanmedian([x[k] for x in v]):>{w}.3f}"
                             for k, w in (("decidido", 10), ("acc_bal", 9), ("acc_abs", 9)))
                  + f"{sum(1 for x in v if not np.isfinite(x['acc_bal'])):13d}")

    per = res["asym_b"]["ev"]
    pairs = [contrast(per, "RCq", "RC"), contrast(per, "RDq", "RD")]
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for _, d in pairs]
    qs = holm(ps)

    print("\nFamilia Holm de 2 (W1, W2), solo sobre TLP asym_b")
    for i, (name, new, old, canal) in enumerate((
            ("acc_bal(RCq) - acc_bal(RC)", "RCq", "RC", "el coseno"),
            ("acc_bal(RDq) - acc_bal(RD)", "RDq", "RD", "la geometria"))):
        ks, d = pairs[i]
        m, wins = float(np.median(d)), int((d > 0).sum())
        dec = [float(np.median([per[s][r]["decidido"] for s in ks])) for r in (new, old)]
        if m >= 0.05 and qs[i] < 0.05 and dec[0] >= dec[1] - 0.02:
            v = f"la banda por secuencia sin etiquetas gana a la global en {canal}"
        elif m <= -0.05 and qs[i] < 0.05:
            v = f"la banda por secuencia sin etiquetas pierde contra la global en {canal}"
        elif abs(m) < 0.02:
            v = f"da igual la banda por secuencia en {canal}"
        else:
            v = "intermedio"
        print(f"    W{i + 1}  {name}  n {len(d):3d}  gana {wins:3d}/{len(d):<3d}  mediana {m:+.3f}  "
              f"p {ps[i]:.1e}  p Holm {qs[i]:.1e}  decidido {dec[0]:.3f} vs {dec[1]:.3f}  {v}")

    print("\nDescriptivo, sin p:")
    for arm in ("asym_b", "asym_s"):
        r = res[arm]
        n5 = [s for s, c in r["cal"].items() if c["ausentes_head"] >= MIN]
        print(f"    {arm}: {len(n5)} de {r['n_all']} secuencias tienen {MIN} o mas fotogramas "
              f"ausentes entre los {K} primeros -- o sea, en las demas una banda por secuencia "
              "SUPERVISADA no seria construible ni con etiquetas")
        if n5:
            print(f"        {', '.join(sorted(n5))}")

    print("\n    dispersion de los umbrales por secuencia (TLP asym_b), contra el global:")
    for k, src in NEW.items():
        lo = np.array([v[k][0] for v in res["asym_b"]["pb"].values()])
        hi = np.array([v[k][1] for v in res["asym_b"]["pb"].values()])
        print(f"        {k}: tau_lo min {lo.min():+.3f} mediana {np.median(lo):+.3f} max "
              f"{lo.max():+.3f} | tau_hi min {hi.min():+.3f} mediana {np.median(hi):+.3f} max "
              f"{hi.max():+.3f} | global {b[src][0]:+.3f}/{b[src][1]:+.3f}")


if __name__ == "__main__":
    main()
