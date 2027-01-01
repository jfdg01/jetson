#!/usr/bin/env python3
"""Does vetoing a PRESENT call on a motion discontinuity buy anything?

    analysis/jump_veto.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-veto-de-continuidad.md. Note 36 measured that 61% of the frames that
fool the deployed gate are DERIVA -- the tracker is looking at a different object, sane box size,
zero overlap with where the target was. A threshold cannot see that; a continuity check might.

  R0  the deployed asymmetric band, exactly as in note 33.
  R4  R0, except a frame it would call PRESENT is called ABSENT when salto > J.

R4 is a veto, so coverage is identical by construction and acc_abs can only rise. What it can break
is acc_bal, and that is what Y2 asks.

Zero device time: reads JSON that is already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abstention import bal  # noqa: E402
from presence_band import TAU_HI, TAU_LO, gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
W = 5  # frozen by the pre-registration, together with the percentile below
PCT = 95


def jumps(boxes: list) -> np.ndarray:
    """max over the last W frames of ||dcentre|| / diagonal of the previous box.

    Computed on the RAW frame index, so "consecutive" means consecutive in the video and not
    consecutive among the frames that survive the finite-score mask. NaN where fewer than W
    preceding steps exist -- a NaN never vetoes.
    """
    n = len(boxes)
    step = np.full(n, np.nan)
    for i in range(1, n):
        a, b = boxes[i - 1], boxes[i]
        if a is None or b is None:
            continue
        diag = float(np.hypot(a[2] - a[0], a[3] - a[1]))
        if not diag:
            continue
        d = np.hypot((b[0] + b[2] - a[0] - a[2]) / 2, (b[1] + b[3] - a[1] - a[3]) / 2)
        step[i] = float(d) / diag
    out = np.full(n, np.nan)
    for i in range(W, n):
        w = step[i - W + 1:i + 1]
        if np.isfinite(w).all():
            out[i] = w.max()
    return out


def sequence(p: Path):
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    n = len(gt)
    conf = np.array([rows.get(i, {}).get("conf", None) or np.nan for i in range(n)], float)
    cos = np.array([rows.get(i, {}).get("conf_cos", None) or np.nan for i in range(n)], float)
    present = np.array([g is not None for g in gt])
    j = jumps([rows.get(i, {}).get("box") for i in range(n)])
    # the same mask gate_transfer.channels uses, so R0 reproduces note 33 frame for frame
    ok = np.isfinite(conf) & np.isfinite(cos)
    if not ok.any() or present[ok].all():
        return None
    return seq, present[ok], conf[ok], j[ok], np.arange(n)[ok]


def load(dirs: list[str]) -> dict:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = s[1:]
    return out


BAND = [TAU_LO, TAU_HI]  # replaced by fit_band(); the deployed pair is only the fallback


def fit_band(seqs: dict) -> tuple[float, float]:
    """The deployed recipe re-run on the calibration set: tau_lo at the 10th percentile of present
    frames, tau_hi at the 95th of absent ones. Note 33 scored R0 with THESE (0.3964 / 0.7302), not
    with the deployed pair, and its three levels are this note's anchor -- see the note for the
    prose-vs-code slip this exposed."""
    pr = np.concatenate([v[1][v[0]] for v in seqs.values()])
    ab = np.concatenate([v[1][~v[0]] for v in seqs.values()])
    return float(np.percentile(pr, 10)), float(np.percentile(ab, 95))


def r0(present, conf):
    lo, hi = BAND
    decided = (conf < lo) | (conf > hi)
    return decided, conf > hi


def fit_j(seqs: dict) -> float:
    """Percentile PCT of salto over the PRESENT frames R0 decides. One number, no grid: by
    construction it vetoes at most 5% of the true presents on the calibration set."""
    v = []
    for present, conf, j, _ in seqs.values():
        decided, _ = r0(present, conf)
        v.append(j[decided & present])
    v = np.concatenate(v)
    return float(np.percentile(v[np.isfinite(v)], PCT))


def rules(present, conf, j, tau_j):
    decided, call = r0(present, conf)
    vetoed = call & np.isfinite(j) & (j > tau_j)
    return (bal(present, call, decided), bal(present, call & ~vetoed, decided), vetoed & decided)


def self_check(fit_seqs: dict, ev_seqs: dict, tau_j: float) -> None:
    assert len(ev_seqs) == 27, len(ev_seqs)
    assert len(fit_seqs) == 33, len(fit_seqs)
    lv = levels(ev_seqs, tau_j)
    for k, want in (("decidido", 0.312), ("acc_bal", 0.668), ("acc_abs", 0.856)):
        assert abs(lv[0][k] - want) < 5e-4, f"R0 {k} {lv[0][k]:.3f}, la nota 33 decia {want}"
    assert abs(lv[0]["decidido"] - lv[1]["decidido"]) < 1e-12, "el veto ha cambiado la cobertura"
    assert jumps([[0, 0, 30, 40]] * (W + 1))[W] == 0.0
    # a 30x40 box has a 50 px diagonal, so a 50 px shift is exactly one diagonal
    assert abs(jumps([[0, 0, 30, 40]] * W + [[30, 40, 60, 80]])[W] - 1.0) < 1e-9
    print(f"self-check ok: n = 27 y 33, R0 reproduce los tres niveles de la nota 33 "
          f"(0.312 / 0.668 / 0.856), el veto no mueve la cobertura, y la aritmetica del salto sale "
          f"0.0 y 1.0 en los casos sinteticos.")


def levels(seqs: dict, tau_j: float) -> list[dict[str, float]]:
    """Per-sequence medians, the aggregation note 33 used -- pooling over frames gives 0.365 for R0
    coverage instead of its 0.312, because long sequences dominate. Same numbers, different question;
    the anchor is note 33's."""
    per = [[rules(*v[:3], tau_j)[w] for v in seqs.values()] for w in (0, 1)]
    return [{k: float(np.nanmedian([p[k] for p in ps])) for k in ps[0]} for ps in per]


def verdict(rid: str, med: float, wins: int, n: int, q: float) -> str:
    if rid == "Y1":
        return "el veto compra" if med >= 0.02 and wins >= 19 and q < 0.05 else "el veto no compra"
    if med > -0.02:
        return "no cuesta (nulo acotado)"
    return "el veto cuesta" if q < 0.05 else "cuesta, sin significacion"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()

    fit_seqs, ev_seqs = load([args.fit]), load([args.eval])
    BAND[:] = fit_band(fit_seqs)
    tau_j = fit_j(fit_seqs)
    print(f"Banda ajustada sobre {Path(args.fit).name}: tau_lo {BAND[0]:.4f} tau_hi {BAND[1]:.4f}")
    if args.self_check:
        self_check(fit_seqs, ev_seqs, tau_j)

    print(f"\nJ = percentil {PCT} del salto sobre los presentes decididos de {Path(args.fit).name}, "
          f"ventana W = {W}: **{tau_j:.4f} diagonales**")

    lv = levels(ev_seqs, tau_j)
    print(f"\nNiveles agregados sobre {Path(args.eval).name} (descriptivo, sin p)")
    print(f"    {'regla':6s} {'decidido':>9s} {'acc_bal':>8s} {'acc_abs':>8s}")
    for name, v in zip(("R0", "R4"), lv):
        print(f"    {name:6s} {v['decidido']:9.3f} {v['acc_bal']:8.3f} {v['acc_abs']:8.3f}")

    from scipy.stats import wilcoxon
    diffs, nan_seqs, vet = {"acc_abs": [], "acc_bal": []}, [], []
    for seq, (present, conf, j, idx) in sorted(ev_seqs.items()):
        a, b, v = rules(present, conf, j, tau_j)
        vet.append((seq, int(v.sum()), int((v & ~present).sum())))
        if any(not np.isfinite(a[k]) or not np.isfinite(b[k]) for k in diffs):
            nan_seqs.append(seq)
            continue
        for k in diffs:
            diffs[k].append(b[k] - a[k])

    ids = [("Y1", "acc_abs"), ("Y2", "acc_bal")]
    res = []
    for _, k in ids:
        d = np.array(diffs[k])
        p = float(wilcoxon(d).pvalue) if np.any(d) else 1.0
        res.append((len(d), float(np.median(d)), int((d > 0).sum()), p))
    qs = holm([r[3] for r in res])
    print("\nFamilia Holm de 2 (Y1, Y2). Wilcoxon pareado sobre diferencias por secuencia")
    print(f"    {'id':4s} {'metrica':9s} {'n':>3s} {'mediana':>9s} {'gana':>7s} {'p':>9s} "
          f"{'p Holm':>9s}  veredicto")
    for (rid, k), r, q in zip(ids, res, qs):
        print(f"    {rid:4s} {k:9s} {r[0]:3d} {r[1]:+9.3f} {r[2]:4d}/{r[0]:<3d} {r[3]:9.1e} "
              f"{q:9.1e}  {verdict(rid, r[1], r[2], r[0], q)}")
    if nan_seqs:
        print(f"    secuencias con acc_bal NaN, excluidas: {', '.join(nan_seqs)}")

    tot, hit = sum(v[1] for v in vet), sum(v[2] for v in vet)
    print(f"\nVetados en total: {tot} fotogramas decididos, {hit} de ellos ausentes "
          f"({hit / tot if tot else float('nan'):.1%} de aciertos del veto)")

    print("\nPara la verificacion visual del §8 del pre-registro:")
    for label, want_present in (("vetado con acierto", False), ("vetado por error", True)):
        best = None
        for seq, (present, conf, j, idx) in ev_seqs.items():
            _, _, v = rules(present, conf, j, tau_j)
            m = v & (present == want_present)
            if not m.any():
                continue
            i = int(np.argmax(np.where(m, conf, -np.inf)))
            if best is None or conf[i] > best[1]:
                best = (seq, float(conf[i]), int(idx[i]), float(j[i]))
        if best is None:
            print(f"    {label}: no hay ningun fotograma de esa categoria")
        else:
            print(f"    {label}: {best[0]}, fotograma {best[2]}, conf {best[1]:.3f}, "
                  f"salto {best[3]:.2f}")


if __name__ == "__main__":
    main()
