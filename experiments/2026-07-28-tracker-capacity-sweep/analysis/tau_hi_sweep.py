#!/usr/bin/env python3
"""Can coverage be widened by moving only tau_hi, leaving the loss-declaring threshold alone?

    analysis/tau_hi_sweep.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-mover-solo-tau-hi.md. Note 32 measured that the 10/95 recipe abstains
on ~69% of frames; note 33 measured that its asymmetry is what carries the accuracy on the absent
class. Both together point at the present side as the place where the width is wasted.

R0  the deployed band: tau_lo at the 10th percentile of present frames, tau_hi at the 95th of absent.
R3  tau_lo untouched, tau_hi moved to the LOWEST absent-percentile on a 50..95 step-5 grid that still
    holds acc_abs >= 0.85 IN SAMPLE, on UAV123. Frozen there, then scored on TLP.

The grid, the step, the search direction and the 0.85 floor are fixed in the pre-registration. Zero
device time.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abstention import CH, bal, paired, r0
from gate_transfer import fit, load  # noqa: E402
from wingrid import holm  # noqa: E402

GRID = tuple(range(50, 100, 5))  # 50..95 step 5, as pre-registered
FLOOR = 0.85  # the acc_abs R0 already achieves on TLP (note 33 §4); "widen without losing ground"


def pooled(seqs: dict) -> tuple[np.ndarray, np.ndarray]:
    return (np.concatenate([v[1][CH] for v in seqs.values()]),
            np.concatenate([v[0] for v in seqs.values()]))


def grid_in_sample(seqs: dict, lo: float) -> list[tuple[int, float, float, float]]:
    """Per grid point, the in-sample decided share and absent-class accuracy, pooled over the
    calibration set. Pooled and not per-sequence: a deployed gate has one pair of numbers."""
    s, pr = pooled(seqs)
    out = []
    for q in GRID:
        hi = float(np.percentile(s[~pr], q))
        m = bal(pr, s > hi, (s < lo) | (s > hi))
        out.append((q, hi, m["decidido"], m["acc_abs"]))
    return out


def pick(rows: list[tuple[int, float, float, float]]) -> tuple[int, float] | None:
    """Lowest percentile whose in-sample acc_abs clears the floor. None means the grid is empty and
    the rule does not exist -- the floor is not lowered after the fact (prereg rule 4)."""
    ok = [r for r in rows if r[3] >= FLOOR]
    return (ok[0][0], ok[0][1]) if ok else None


def self_check(ev: dict, fit_seqs: dict, a: dict, rows: list) -> None:
    assert len(ev) == 27, f"eval n = {len(ev)}, esperado 27"
    assert len(fit_seqs) == 33, f"fit n = {len(fit_seqs)}, esperado 33"
    for metric, want in (("decidido", 0.312), ("acc_bal", 0.668), ("acc_abs", 0.856)):
        got = float(np.nanmedian([v[metric] for v in a.values()]))
        assert abs(got - want) < 5e-4, (metric, got, want)
    hi95 = [r[1] for r in rows if r[0] == 95][0]
    assert abs(hi95 - 0.7302) < 5e-4, ("p95 no reproduce el tau_hi de R0", hi95)
    print("self-check ok: R0 sobre TLP reproduce la nota 33 §4 (0.312 / 0.668 / 0.856), "
          "n = 27 y 33, y el percentil 95 de la rejilla da el tau_hi desplegado.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True, nargs="+")
    ap.add_argument("--eval", required=True, nargs="+")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()

    fit_seqs, ev_seqs = load(args.fit), load(args.eval)
    lo, hi0 = fit(fit_seqs, CH)
    rows = grid_in_sample(fit_seqs, lo)
    a = {sq: r0(pr, sig[CH], lo, hi0) for sq, (pr, sig) in ev_seqs.items()}
    if args.self_check:
        self_check(ev_seqs, fit_seqs, a, rows)

    print(f"\nRejilla DENTRO de muestra sobre {Path(args.fit[0]).name} "
          f"(tau_lo fijo en {lo:.4f}, suelo acc_abs {FLOOR})")
    print(f"    {'pct':>4s} {'tau_hi':>9s} {'decidido':>10s} {'acc_abs':>9s}  suelo")
    for q, hi, dec, acc in rows:
        print(f"    {q:4d} {hi:9.4f} {dec:10.3f} {acc:9.3f}  {'si' if acc >= FLOOR else 'NO'}")

    chosen = pick(rows)
    if chosen is None:
        print(f"\nNingun percentil de la rejilla mantiene acc_abs >= {FLOOR} dentro de muestra. "
              "R3 no existe y la tanda se reporta vacia (regla 4 del pre-registro).")
        return
    q3, hi3 = chosen
    print(f"\nR3 elegido dentro de muestra: percentil {q3}, tau_hi {hi3:.4f} "
          f"(R0 usa el 95, tau_hi {hi0:.4f}). tau_lo sin tocar.")

    b = {sq: r0(pr, sig[CH], lo, hi3) for sq, (pr, sig) in ev_seqs.items()}
    print(f"\nNiveles sobre {Path(args.eval[0]).name} (medianas por secuencia, umbrales congelados)")
    print(f"    {'regla':6s} {'n':>3s} {'decidido':>10s} {'acc_bal':>9s} {'acc_abs':>9s} "
          f"{'sin acc_bal':>12s}")
    for name, per in (("R0", a), ("R3", b)):
        print(f"    {name:6s} {len(per):3d} "
              f"{np.median([v['decidido'] for v in per.values()]):10.3f} "
              f"{np.nanmedian([v['acc_bal'] for v in per.values()]):9.3f} "
              f"{np.nanmedian([v['acc_abs'] for v in per.values()]):9.3f} "
              f"{sum(1 for v in per.values() if not np.isfinite(v['acc_bal'])):12d}")
    for name, per in (("R0", a), ("R3", b)):
        for m in ("acc_bal", "acc_abs"):
            n = sorted(s for s, v in per.items() if not np.isfinite(v[m]))
            if n:
                print(f"    {name} sin {m}: {', '.join(n)}")

    res = [paired(b, a, "decidido"), paired(b, a, "acc_abs")]
    qs = holm([r[3] for r in res])
    print("\nFamilia Holm de 2 (V1, V2). R3 - R0, pareado por secuencia")
    print(f"    {'id':4s} {'metrica':10s} {'n':>3s} {'d mediana':>10s} {'gana':>7s} "
          f"{'p':>9s} {'p Holm':>9s}  veredicto")
    for rid, m, r, q in zip(("V1", "V2"), ("decidido", "acc_abs"), res, qs):
        if rid == "V1":
            v = ("ensancha" if r[1] >= 0.10 and r[2] >= 19 and q < 0.05
                 else "no ensancha" if abs(r[1]) <= 0.03 else "intermedio")
        else:
            v = ("sin coste en la clase ausente" if r[1] >= -0.05
                 else "ensancha pagando la clase ausente")
        print(f"    {rid:4s} {m:10s} {r[0]:3d} {r[1]:+10.3f} {r[2]:4d}/{r[0]:<2d} "
              f"{r[3]:9.1e} {q:9.1e}  {v}")

    n, d, w, _ = paired(b, a, "acc_bal")
    print(f"\nDescriptivo, sin p: acc_bal R3 - R0, mediana pareada {d:+.3f}, gana {w}/{n}")


if __name__ == "__main__":
    main()
