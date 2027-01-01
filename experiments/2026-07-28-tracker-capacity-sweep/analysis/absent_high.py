#!/usr/bin/env python3
"""When the target is gone and the peak is still high, where is the box looking?

    analysis/absent_high.py --dirs raw/tlp-presence27 raw/asym-lt --self-check

Pre-registered in notes/PREREG-que-mira-la-caja-cuando-acierta-mal.md. Note 34 8 blames the cliff on
the signal rather than the gate, but never measured it. Two competing mechanisms for an absent frame
scoring above tau_hi:

  anchoring  the box sits where the target was last seen and the peak matches background there
  drift      the box has walked off to a distractor that matches the template

Same consequence for the gate, opposite fixes. They are told apart by displacement from the last
present box, in diagonals of that box. Zero device time.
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
MIN_PER_GROUP = 3  # fewer than this and a per-sequence median means nothing
SEP = 0.5  # half a diagonal: below it the two boxes overlap and the question is undecidable


def displacement(box: list, ref: list) -> float:
    """Centre-to-centre distance in diagonals of the reference box. Normalising by the reference is
    what makes a distant aircraft comparable to a person in the foreground."""
    (x0, y0, x1, y1), (rx0, ry0, rx1, ry1) = box, ref
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]) - np.array([(rx0 + rx1) / 2, (ry0 + ry1) / 2])
    diag = float(np.hypot(rx1 - rx0, ry1 - ry0))
    return float(np.hypot(*c) / diag) if diag else float("nan")


def sequence(p: Path) -> tuple[str, np.ndarray, np.ndarray, np.ndarray] | None:
    """(seq, conf, d, frame) over the absent frames that have both a finite conf and a preceding
    present box. Absent frames before the first present one have no reference and are dropped.
    The frame index is carried so the visual check can open the actual frame."""
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf, d, frame, ref = [], [], [], None
    for i, g in enumerate(gt):
        r = rows.get(i)
        if r is None or r.get("box") is None:
            continue
        if g is not None:
            ref = r["box"]
            continue
        c = r.get("conf")
        if ref is None or c is None or not np.isfinite(c):
            continue
        conf.append(float(c))
        d.append(displacement(r["box"], ref))
        frame.append(i)
    if not conf:
        return None
    return seq, np.array(conf), np.array(d), np.array(frame)


def load(dirs: list[str]) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = (s[1], s[2], s[3])
    return out


def groups(seqs: dict) -> tuple[dict[str, tuple[float, float]], list[str]]:
    """Per-sequence median displacement in the HIGH (conf > tau_hi, fools the gate) and LOW
    (conf < tau_lo, gate is right) groups. Sequences short of MIN_PER_GROUP either side are named,
    not silently dropped."""
    keep, short = {}, []
    for sq, (conf, d, _) in seqs.items():
        hi, lo = d[conf > TAU_HI], d[conf < TAU_LO]
        hi, lo = hi[np.isfinite(hi)], lo[np.isfinite(lo)]
        if len(hi) < MIN_PER_GROUP or len(lo) < MIN_PER_GROUP:
            short.append(sq)
            continue
        keep[sq] = (float(np.median(hi)), float(np.median(lo)))
    return keep, sorted(short)


def paired(g: dict) -> tuple[int, float, int, float]:
    from scipy.stats import wilcoxon
    d = np.array([hi - lo for hi, lo in g.values()], float)
    d = d[np.isfinite(d)]
    if not len(d):
        return 0, float("nan"), 0, 1.0
    p = float(wilcoxon(d).pvalue) if np.any(d) else 1.0
    return len(d), float(np.median(d)), int((d < 0).sum()), p


def verdict(m: float, wins: int, q: float) -> str:
    if abs(m) < SEP:
        return "el desplazamiento no distingue"
    if m <= -SEP and wins >= 19 and q < 0.05:
        return "anclaje"
    if m >= SEP and wins >= 19 and q < 0.05:
        return "deriva a distractor"
    return "intermedio"


def self_check(sets: dict) -> None:
    assert len(sets["tlp-presence27"][0]) == 27, len(sets["tlp-presence27"][0])
    assert len(sets["asym-lt"][0]) == 33, len(sets["asym-lt"][0])
    d = displacement([10, 10, 30, 40], [10, 10, 30, 40])
    assert d == 0.0, d
    # 3-4-5: a 30x40 box has a 50 px diagonal, so a 50 px shift is exactly one diagonal
    assert abs(displacement([30, 40, 60, 80], [0, 0, 30, 40]) - 1.0) < 1e-9
    print(f"self-check ok: n = 27 y 33, y el desplazamiento de una caja consigo misma es 0 "
          f"(umbrales desplegados tau_lo {TAU_LO}, tau_hi {TAU_HI}).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dirs", required=True, nargs="+")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()

    sets = {}
    for d in args.dirs:
        seqs = load([d])
        sets[Path(d).name] = (seqs, *groups(seqs))
    if args.self_check:
        self_check(sets)

    print(f"\nDesplazamiento de la caja en fotogramas AUSENTES, en diagonales de la última caja "
          f"presente\nGrupos por los umbrales desplegados: ALTA = conf > {TAU_HI}, "
          f"BAJA = conf < {TAU_LO}")
    print(f"\n    {'conjunto':18s} {'n':>3s} {'d ALTA':>9s} {'d BAJA':>9s} {'cortas':>7s}")
    for name, (_, g, short) in sets.items():
        hi = np.median([v[0] for v in g.values()]) if g else float("nan")
        lo = np.median([v[1] for v in g.values()]) if g else float("nan")
        print(f"    {name:18s} {len(g):3d} {hi:9.3f} {lo:9.3f} {len(short):7d}")
    for name, (_, _, short) in sets.items():
        if short:
            print(f"    {name} sin 3 fotogramas en algún grupo: {', '.join(short)}")

    ids = [("W1", "tlp-presence27"), ("W2", "asym-lt")]
    res = [paired(sets[n][1]) for _, n in ids if n in sets]
    qs = holm([r[3] for r in res])
    print("\nFamilia Holm de 2 (W1, W2). ALTA - BAJA, pareado por secuencia")
    print(f"    {'id':4s} {'conjunto':18s} {'n':>3s} {'d mediana':>10s} {'ALTA<BAJA':>10s} "
          f"{'p':>9s} {'p Holm':>9s}  veredicto")
    for (rid, name), r, q in zip(ids, res, qs):
        print(f"    {rid:4s} {name:18s} {r[0]:3d} {r[1]:+10.3f} {r[2]:6d}/{r[0]:<3d} "
              f"{r[3]:9.1e} {q:9.1e}  {verdict(r[1], r[2], q)}")

    seqs, g, _ = sets["tlp-presence27"]
    if g:
        pick = min(g, key=lambda s: g[s][0])
        conf, dd, frame = seqs[pick]
        idx = int(np.argmax(np.where(conf > TAU_HI, conf, -np.inf)))
        print(f"\nPara la verificación visual del §7 del pre-registro: secuencia {pick} "
              f"(d ALTA mediana {g[pick][0]:.3f}). Fotograma ausente de conf más alta: "
              f"{frame[idx]}, conf {conf[idx]:.3f}, d {dd[idx]:.3f}")


if __name__ == "__main__":
    main()
