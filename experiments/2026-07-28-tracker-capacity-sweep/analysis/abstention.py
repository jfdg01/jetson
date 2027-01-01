#!/usr/bin/env python3
"""Does the abstention band buy anything, at matched coverage?

    analysis/abstention.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-abstention-worth-it.md. Two decision rules, both fitted on UAV123 and
frozen onto TLP:

  R0  the deployed asymmetric band: tau_lo at the 10th percentile of present frames, tau_hi at the
      95th of absent frames, everything between them UNSURE.
  R1  a single threshold at Youden's J, deciding the k frames furthest from it -- where k is
      whatever R0 decided on that same sequence.

Matching k per sequence is the whole point: a gate that only judges extreme scores looks accurate
because extremes are easy. The question is whether the asymmetric PLACEMENT beats the trivial one
when both are allowed the same number of calls.

Zero device time: reads JSON that is already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate_transfer import fit, load  # noqa: E402
from wingrid import holm  # noqa: E402

CH = "conf"  # the deployed channel; note 32 measured that the choice of channel moves a few points


def youden(seqs: dict) -> float:
    """The threshold maximising TPR - FPR over the pooled calibration set, searched on the observed
    scores themselves so no grid resolution is smuggled in."""
    s = np.concatenate([v[1][CH] for v in seqs.values()])
    pr = np.concatenate([v[0] for v in seqs.values()])
    cand = np.unique(s)
    tpr = np.array([(s[pr] > t).mean() for t in cand])
    fpr = np.array([(s[~pr] > t).mean() for t in cand])
    return float(cand[np.argmax(tpr - fpr)])


def bal(present: np.ndarray, present_call: np.ndarray, decided: np.ndarray) -> dict:
    """Balanced accuracy over the decided frames, plus the absent half on its own.

    The absent half is reported separately because that is what the asymmetry of R0 exists to
    protect: declaring loss. NaN and not zero when a class was never decided."""
    dp, da = decided & present, decided & ~present
    out = {"decidido": float(decided.mean()), "acc_abs": float("nan"), "acc_bal": float("nan")}
    if da.any():
        out["acc_abs"] = float((~present_call[da]).mean())
    if dp.any() and da.any():
        out["acc_bal"] = float((present_call[dp].mean() + out["acc_abs"]) / 2)
    return out


def r0(present: np.ndarray, s: np.ndarray, lo: float, hi: float) -> dict:
    absent_call, present_call = s < lo, s > hi
    return bal(present, present_call, absent_call | present_call)


def r1(present: np.ndarray, s: np.ndarray, tau: float, k: int) -> dict:
    """Decide the k frames furthest from tau. Ties in |s - tau| break by ascending frame index --
    argsort with kind='stable' over the negated distance, which is deterministic."""
    decided = np.zeros(len(s), bool)
    decided[np.argsort(-np.abs(s - tau), kind="stable")[:k]] = True
    return bal(present, s > tau, decided)


def rules(seqs: dict, lo: float, hi: float, tau: float) -> tuple[dict, dict]:
    a, b = {}, {}
    for sq, (pr, sig) in seqs.items():
        s = sig[CH]
        a[sq] = r0(pr, s, lo, hi)
        b[sq] = r1(pr, s, tau, int(round(a[sq]["decidido"] * len(s))))
    return a, b


def paired(a: dict, b: dict, metric: str) -> tuple[int, float, int, float]:
    """Wilcoxon over per-sequence differences. Never a difference of medians."""
    from scipy.stats import wilcoxon
    d = np.array([a[s][metric] - b[s][metric] for s in sorted(set(a) & set(b))], float)
    d = d[np.isfinite(d)]
    if not len(d):
        return 0, float("nan"), 0, 1.0
    p = float(wilcoxon(d).pvalue) if np.any(d) else 1.0
    return len(d), float(np.median(d)), int((d > 0).sum()), p


def verdict(m: float, w: int, n: int, q: float) -> str:
    if m >= 0.05 and w >= 19 and q < 0.05:
        return "la banda compra"
    if abs(m) <= 0.02:
        return "la banda no compra nada"
    return "intermedio"


def nan_names(per: dict, metric: str) -> list[str]:
    return sorted(s for s, v in per.items() if not np.isfinite(v[metric]))


def self_check(ev: dict, fit_seqs: dict, a: dict, b: dict) -> None:
    assert len(ev) == 27, f"eval n = {len(ev)}, esperado 27"
    assert len(fit_seqs) == 33, f"fit n = {len(fit_seqs)}, esperado 33"
    for metric, want in (("decidido", 0.312), ("acc_bal", 0.668)):
        got = float(np.nanmedian([v[metric] for v in a.values()]))
        assert abs(got - want) < 5e-4, (metric, got, want)
    bad = [s for s in a if abs(a[s]["decidido"] - b[s]["decidido"]) > 0.01]
    assert not bad, f"igualado de cobertura roto en {bad}"
    print("self-check ok: R0 sobre TLP reproduce la nota 32 §4 (0.312 / 0.668), "
          "n = 27 y 33, y el igualado de cobertura falla en 0 secuencias.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True, nargs="+")
    ap.add_argument("--eval", required=True, nargs="+")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()

    fit_seqs, ev_seqs = load(args.fit), load(args.eval)
    lo, hi = fit(fit_seqs, CH)
    tau = youden(fit_seqs)
    a, b = rules(ev_seqs, lo, hi, tau)
    if args.self_check:
        self_check(ev_seqs, fit_seqs, a, b)

    print(f"\nAjuste sobre {Path(args.fit[0]).name}, canal {CH}: "
          f"R0 tau_lo {lo:.4f} tau_hi {hi:.4f} | R1 tau_j {tau:.4f}")
    print(f"\nNiveles sobre {Path(args.eval[0]).name} (medianas por secuencia, umbrales congelados)")
    print(f"    {'regla':6s} {'n':>3s} {'decidido':>10s} {'acc_bal':>9s} {'acc_abs':>9s} "
          f"{'sin acc_bal':>12s}")
    for name, per in (("R0", a), ("R1", b)):
        print(f"    {name:6s} {len(per):3d} "
              f"{np.median([v['decidido'] for v in per.values()]):10.3f} "
              f"{np.nanmedian([v['acc_bal'] for v in per.values()]):9.3f} "
              f"{np.nanmedian([v['acc_abs'] for v in per.values()]):9.3f} "
              f"{len(nan_names(per, 'acc_bal')):12d}")
    for name, per in (("R0", a), ("R1", b)):
        for m in ("acc_bal", "acc_abs"):
            n = nan_names(per, m)
            if n:
                print(f"    {name} sin {m}: {', '.join(n)}")

    rows = [("U1", "acc_bal"), ("U2", "acc_abs")]
    res = [paired(a, b, m) for _, m in rows]
    qs = holm([r[3] for r in res])
    print("\nFamilia Holm de 2 (U1, U2). R0 - R1, pareado por secuencia")
    print(f"    {'id':4s} {'metrica':10s} {'n':>3s} {'d mediana':>10s} {'gana':>7s} "
          f"{'p':>9s} {'p Holm':>9s}  veredicto")
    for (rid, m), r, q in zip(rows, res, qs):
        print(f"    {rid:4s} {m:10s} {r[0]:3d} {r[1]:+10.3f} {r[2]:4d}/{r[0]:<2d} "
              f"{r[3]:9.1e} {q:9.1e}  {verdict(r[1], r[2], r[0], q)}")


if __name__ == "__main__":
    main()
