#!/usr/bin/env python3
"""What kind of failure is a false "present"? Three classes, IoU and box size against the last
present box.

    analysis/false_present.py --dirs raw/tlp-presence27 raw/asym-lt --self-check

Pre-registered in notes/PREREG-taxonomia-del-falso-presente.md. Note 35 measured that centre
displacement cannot answer this: a box that swallows the scene has its centre pinned, so it scores
as "anchored" while being a third failure. IoU penalises displacement and bloat at once.

No paired contrast between two groups here -- requiring frames on both sides of the band is what
dropped note 35's n to 15. Zero device time.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from presence_band import TAU_HI, gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
BLOAT, OVERLAP, MIN_FRAMES = 4.0, 0.5, 5  # all three frozen by the pre-registration
CLASSES = ("REVENTON", "ANCLAJE", "DERIVA")


def area(b) -> float:
    return max(b[2] - b[0], 0) * max(b[3] - b[1], 0)


def iou(a, b) -> float:
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = area(a) + area(b) - ix
    return ix / u if u else 0.0


def classify(box, ref, a0: float) -> str:
    """Order matters and is frozen: a bloated box can overlap the last present one by sheer
    inclusion, so REVENTON is tested first or ANCLAJE absorbs it."""
    if a0 and area(box) / a0 > BLOAT:
        return "REVENTON"
    return "ANCLAJE" if iou(box, ref) >= OVERLAP else "DERIVA"


def sequence(p: Path):
    """(seq, rows) for the absent frames scoring above tau_hi that have a preceding present box."""
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    r0 = rows.get(0)
    if not r0 or r0.get("box") is None:
        return None
    a0, ref, out = area(r0["box"]), None, []
    for i, g in enumerate(gt):
        r = rows.get(i)
        if r is None or r.get("box") is None:
            continue
        if g is not None:
            ref = r["box"]
            continue
        c = r.get("conf")
        if ref is None or c is None or not np.isfinite(c) or c <= TAU_HI:
            continue
        out.append({"i": i, "conf": float(c), "iou": iou(r["box"], ref),
                    "ratio": area(r["box"]) / a0 if a0 else float("nan"),
                    "clase": classify(r["box"], ref, a0)})
    # a sequence with zero false-presents is kept as an empty list, not dropped: "the gate is never
    # fooled here" is a fact about it, and dropping it would silently change the n the prereg anchors
    return seq, out


def load(dirs: list[str]) -> dict[str, list]:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = s[1]
    return out


def shares(rows: list) -> dict[str, float]:
    return {c: sum(r["clase"] == c for r in rows) / len(rows) for c in CLASSES}


def keep(seqs: dict) -> tuple[dict[str, dict[str, float]], list[str]]:
    ok = {s: shares(r) for s, r in seqs.items() if len(r) >= MIN_FRAMES}
    return ok, sorted(s for s, r in seqs.items() if len(r) < MIN_FRAMES)


def binom(wins: int, n: int) -> float:
    from scipy.stats import binomtest
    return float(binomtest(wins, n, 0.5).pvalue) if n else 1.0


def verdict(wins: int, q: float) -> str:
    if wins >= 19 and q < 0.05:
        return "anclaje domina"
    if wins <= 8:
        return "anclaje no domina"
    return "intermedio"


def self_check(sets: dict) -> None:
    assert len(sets["tlp-presence27"][0]) == 27, len(sets["tlp-presence27"][0])
    assert len(sets["asym-lt"][0]) == 33, len(sets["asym-lt"][0])
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1.0
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0
    b = shares(sets["tlp-presence27"][0]["Billiards2"])["REVENTON"]
    assert b > 0.9, f"Billiards2 REVENTON {b:.3f}, la imagen de la nota 35 §5 decia otra cosa"
    print(f"self-check ok: n = 27 y 33, IoU 1.0/0.0 en el caso sintetico, y Billiards2 sale "
          f"REVENTON en el {b:.1%} de sus falsos-presentes, como en la imagen de la nota 35 §5.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dirs", required=True, nargs="+")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()

    sets = {}
    for d in args.dirs:
        seqs = load([d])
        sets[Path(d).name] = (seqs, *keep(seqs))
    if args.self_check:
        self_check(sets)

    print(f"\nFotogramas AUSENTES con conf > {TAU_HI} (los que enganan a la puerta), clasificados "
          f"contra la ultima caja presente\nREVENTON ratio > {BLOAT} | ANCLAJE iou >= {OVERLAP} | "
          f"DERIVA el resto. Orden de evaluacion fijo.")
    print(f"\n    {'conjunto':18s} {'seq':>4s} {'fotogramas':>11s} "
          f"{'REVENTON':>9s} {'ANCLAJE':>8s} {'DERIVA':>7s} {'iou':>6s} {'ratio':>7s}")
    for name, (seqs, _, _) in sets.items():
        allr = [r for rr in seqs.values() for r in rr]
        sh = shares(allr)
        print(f"    {name:18s} {len(seqs):4d} {len(allr):11d} "
              f"{sh['REVENTON']:9.3f} {sh['ANCLAJE']:8.3f} {sh['DERIVA']:7.3f} "
              f"{np.median([r['iou'] for r in allr]):6.3f} "
              f"{np.median([r['ratio'] for r in allr]):7.2f}")

    for name, (_, ok, short) in sets.items():
        if short:
            print(f"    {name} con menos de {MIN_FRAMES} falsos-presentes: {', '.join(short)}")

    ids = [("X1", "tlp-presence27"), ("X2", "asym-lt")]
    res = []
    for _, name in ids:
        ok = sets[name][1]
        wins = sum(1 for v in ok.values() if v["ANCLAJE"] > 0.5)
        res.append((len(ok), wins, binom(wins, len(ok))))
    qs = holm([r[2] for r in res])
    print("\nFamilia Holm de 2 (X1, X2). Binomial de dos colas contra p = 0.5")
    print(f"    {'id':4s} {'conjunto':18s} {'n':>3s} {'ANCLAJE>0.5':>12s} {'p':>9s} "
          f"{'p Holm':>9s}  veredicto")
    for (rid, name), r, q in zip(ids, res, qs):
        print(f"    {rid:4s} {name:18s} {r[0]:3d} {r[1]:8d}/{r[0]:<3d} {r[2]:9.1e} {q:9.1e}  "
              f"{verdict(r[1], q)}")

    seqs, ok, _ = sets["tlp-presence27"]
    print("\nPara la verificacion visual del §7 del pre-registro:")
    for c in ("ANCLAJE", "DERIVA"):
        if not ok:
            break
        pick = max(ok, key=lambda s: ok[s][c])
        cand = [r for r in seqs[pick] if r["clase"] == c]
        if not cand:
            print(f"    {c}: {pick} no tiene ningun fotograma de esa clase")
            continue
        r = max(cand, key=lambda r: r["conf"])
        print(f"    {c}: {pick} (proporcion {ok[pick][c]:.2f}), fotograma {r['i']}, "
              f"conf {r['conf']:.3f}, iou {r['iou']:.3f}, ratio {r['ratio']:.1f}")


if __name__ == "__main__":
    main()
