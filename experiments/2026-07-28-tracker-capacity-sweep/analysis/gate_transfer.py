#!/usr/bin/env python3
"""Which channel supports a gate that survives a change of dataset?

    analysis/gate_transfer.py --fit raw/asym-lt --eval raw/tlp-presence27
    analysis/gate_transfer.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-gate-channel-transfer.md. Calibrate tau_lo/tau_hi on ONE dataset with
the recipe that produced the deployed gate (10th percentile over present frames, 95th over absent),
freeze them, and score on a dataset that was never used to fit anything.

Zero device time: everything here reads JSON that is already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from presence_band import TAU_HI, TAU_LO, gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
CHANNELS = ("conf", "cos", "combo")


def z(v: np.ndarray) -> np.ndarray:
    return (v - v.mean()) / (v.std() or 1.0)


def channels(p: Path) -> tuple[str, np.ndarray, dict[str, np.ndarray]] | None:
    """The three candidate signals for one result file, on the frames where both raws are finite.

    The z recipe is replicated from presence_band.score_combo rather than imported, because that
    function returns an AUC and not the series. Prereg 2 said "imported frozen"; it is copied
    frozen instead, which is a prose-vs-code slip and is recorded in the note rather than papered
    over. The arithmetic is identical: standardise WITHIN the sequence, then take the min.
    """
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf = np.array([rows.get(i, {}).get("conf", None) or np.nan for i in range(len(gt))], float)
    cos = np.array([rows.get(i, {}).get("conf_cos", None) or np.nan for i in range(len(gt))], float)
    present = np.array([g is not None for g in gt])
    ok = np.isfinite(conf) & np.isfinite(cos)
    if not ok.any() or present[ok].all():
        return None  # no absent frame: the question does not apply, it is not a zero
    return seq, present[ok], {"conf": conf[ok], "cos": cos[ok],
                              "combo": np.minimum(z(conf[ok]), z(cos[ok]))}


def load(d: list[str]) -> dict[str, tuple[np.ndarray, dict[str, np.ndarray]]]:
    out = {}
    for p in jsons(d):
        c = channels(p)
        if c:
            out[c[0]] = (c[1], c[2])
    return out


def fit(seqs: dict, ch: str) -> tuple[float, float]:
    """tau_lo at 90% TPR, tau_hi at 5% FPR -- the recipe of presence.thresholds, pooled over the
    calibration set. Pooled and not per-sequence on purpose: a gate you deploy has one pair of
    numbers, not one pair per clip."""
    s = np.concatenate([v[1][ch] for v in seqs.values()])
    pr = np.concatenate([v[0] for v in seqs.values()])
    return float(np.percentile(s[pr], 10)), float(np.percentile(s[~pr], 95))


def score(present: np.ndarray, s: np.ndarray, lo: float, hi: float) -> dict:
    """`decidido` = share of frames the gate is willing to call. `acc_bal` = balanced accuracy over
    exactly those frames. Both, always: a gate that decides nothing scores a perfect accuracy."""
    absent_call, present_call = s < lo, s > hi
    decided = absent_call | present_call
    out = {"decidido": float(decided.mean())}
    dp, da = decided & present, decided & ~present
    if dp.any() and da.any():
        out["acc_bal"] = float((present_call[dp].mean() + absent_call[da].mean()) / 2)
    else:
        out["acc_bal"] = float("nan")  # one class never decided; not an accuracy of zero
    return out


def evaluate(seqs: dict, taus: dict) -> dict[str, dict[str, dict]]:
    return {ch: {sq: score(pr, sig[ch], *taus[ch]) for sq, (pr, sig) in seqs.items()}
            for ch in CHANNELS}


def paired(a: dict, b: dict, metric: str) -> tuple[int, float, int, float]:
    """Wilcoxon over the per-sequence differences. Never a difference of medians -- that mistake is
    already in three notes of this sweep."""
    from scipy.stats import wilcoxon
    common = sorted(set(a) & set(b))
    d = np.array([a[s][metric] - b[s][metric] for s in common], float)
    d = d[np.isfinite(d)]
    if not len(d):
        return 0, float("nan"), 0, 1.0
    p = float(wilcoxon(d).pvalue) if np.any(d) else 1.0
    return len(d), float(np.median(d)), int((d > 0).sum()), p


def verdict_t1(m: float, w: int, n: int, q: float) -> str:
    if m >= 0.10 and w >= 19 and q < 0.05:
        return "el coseno decide mas"
    if abs(m) <= 0.03:
        return "sin diferencia"
    return "intermedio"


def verdict_t2(m: float) -> str:
    return "sin coste de acierto" if m >= -0.05 else "decide mas pero peor"


def levels(name: str, ev: dict, taus: dict) -> None:
    print(f"\nNiveles sobre {name} (medianas por secuencia)")
    print(f"    {'canal':8s} {'n':>3s} {'tau_lo':>9s} {'tau_hi':>9s} "
          f"{'decidido':>10s} {'acc_bal':>9s} {'sin acc':>8s}")
    for ch in CHANNELS:
        per = ev[ch]
        dec = np.array([v["decidido"] for v in per.values()])
        acc = np.array([v["acc_bal"] for v in per.values()])
        print(f"    {ch:8s} {len(per):3d} {taus[ch][0]:9.4f} {taus[ch][1]:9.4f} "
              f"{np.median(dec):10.3f} {np.nanmedian(acc):9.3f} "
              f"{int(np.isnan(acc).sum()):8d}")


def self_check(ev_seqs: dict, fit_seqs: dict) -> None:
    """The new scorer must reproduce the old numbers before anyone reads a new one."""
    assert len(ev_seqs) == 27, f"eval n = {len(ev_seqs)}, esperado 27"
    assert len(fit_seqs) == 33, f"fit n = {len(fit_seqs)}, esperado 33"
    lo, hi, uns = [], [], []
    for pr, sig in ev_seqs.values():
        s = sig["conf"]
        lo.append((s < TAU_LO).mean())
        hi.append((s > TAU_HI).mean())
        uns.append(((s >= TAU_LO) & (s <= TAU_HI)).mean())
    for got, want, tag in ((np.median(lo), 0.114, "< tau_lo"),
                           (np.median(hi), 0.143, "> tau_hi"),
                           (np.median(uns), 0.703, "UNSURE")):
        assert abs(got - want) < 5e-4, (tag, got, want)
    print("self-check ok: la puerta desplegada sobre TLP reproduce la nota 31 §7 "
          "(0.114 / 0.703 / 0.143) y los dos n son 27 y 33.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True, nargs="+", help="dir(s) to calibrate on")
    ap.add_argument("--eval", required=True, nargs="+", help="dir(s) to score on, frozen")
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    fit_seqs, ev_seqs = load(a.fit), load(a.eval)
    if a.self_check:
        self_check(ev_seqs, fit_seqs)

    taus = {ch: fit(fit_seqs, ch) for ch in CHANNELS}
    ev = evaluate(ev_seqs, taus)
    levels(f"{Path(a.eval[0]).name} (evaluacion, umbrales congelados)", ev, taus)
    levels(f"{Path(a.fit[0]).name} (control, DENTRO de muestra)", evaluate(fit_seqs, taus), taus)

    rows = [("T1", "cos - conf", "decidido") + paired(ev["cos"], ev["conf"], "decidido"),
            ("T2", "cos - conf", "acc_bal") + paired(ev["cos"], ev["conf"], "acc_bal")]
    qs = holm([r[6] for r in rows])
    print("\nFamilia Holm de 2 (T1, T2). T3 fuera, descriptivo")
    print(f"    {'id':4s} {'contraste':12s} {'metrica':10s} {'n':>3s} {'d mediana':>10s} "
          f"{'gana':>7s} {'p':>9s} {'p Holm':>9s}  veredicto")
    for r, q in zip(rows, qs):
        v = verdict_t1(r[4], r[5], r[3], q) if r[0] == "T1" else verdict_t2(r[4])
        print(f"    {r[0]:4s} {r[1]:12s} {r[2]:10s} {r[3]:3d} {r[4]:+10.3f} "
              f"{r[5]:4d}/{r[3]:<2d} {r[6]:9.1e} {q:9.1e}  {v}")

    print("\nT3  combo - cos, descriptivo, sin p")
    for m in ("decidido", "acc_bal"):
        n, d, w, _ = paired(ev["combo"], ev["cos"], m)
        print(f"    {m:10s} mediana pareada {d:+.3f}, gana {w}/{n}")


if __name__ == "__main__":
    main()
