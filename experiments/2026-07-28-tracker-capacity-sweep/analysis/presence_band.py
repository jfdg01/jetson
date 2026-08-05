#!/usr/bin/env python3
"""The ~0.71 presence ceiling: is it the surrogate, or is it AsymTrack-B?

`notes/PREREG-presence-across-the-band.md`. Nota 09 measured `presence_auc` 0.711 and an
independent cosine verifier at 0.714 and called it "two independent verifiers, the same mediocre
ceiling" -- but both read the SAME network. The cheap band gives the factorisation: `asym_s` is
`asym_b` with only the window geometry changed (237 keys, same shapes), `asym_t` is `asym_s` with
only the depth changed. So window and depth can be priced apart on the presence axis.

    analysis/presence_band.py raw/lt-presence33 raw/asym-conf

G1  {asym_s, asym_t} - asym_b on {presence_auc, cos_auc}, one Holm family of 4, n=33.
    Techo del sustituto if every |d| <= 0.05; ligado a la arquitectura if any cell > +0.10 with
    >= 22/33 in one direction and Holm < 0.05; intermedio in between, and it is called that.
    Directional prediction: |d(asym_s - asym_b)| > |d(asym_t - asym_s)| on presence_auc -- the
    surrogate reads the response map INSIDE the search window, so geometry should move it more
    than capacity does. Note 29 measured the mIoU side (window -0.009, depth -0.009 more).
G2  same two arms on {f_lt, maxgm}, own Holm family of 4. Anchors: asym_b 0.826 / 0.482.
G3  the cv2 binary channel (`box=None`), which has no tau to sweep, so its MaxGM is a POINT.
    Compared against the control's MaxGM evaluated at a point too -- the deployed tau_lo/tau_hi --
    and not against its max over tau, which is the comparison nota 13 already got burned by.
G4  descriptive, no threshold: does combining the two mediocre verifiers beat either? Per-sequence
    z-score of each, then the min. Built after the fact on this run's own data; that is the caveat,
    not a footnote.

Self-check: `--self-check` re-derives nota 09's anchors from `raw/asym-conf` alone and fails if
any of the three has moved.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from presence import roc_auc, score_one, sweep  # noqa: E402
from wingrid import holm  # noqa: E402

REF = "asym_b"
CONF_ARMS = ["asym_s", "asym_t"]
BIN_ARMS = ["cv_nano", "cv_vit"]
TAU_LO, TAU_HI = 0.3920, 0.7293  # the deployed LOSS_GATE, fitted in nota 09 on the even half


def jsons(dirs: list[str]) -> list[Path]:
    return [p for d in dirs for p in sorted(Path(d).glob("*.json")) if p.stem != "manifest"]


def gt_of(p: Path) -> tuple[str, str, list]:
    m = json.loads(p.read_text())["meta"]
    return m["arm"], m["seq"], data.boxes(m["seq"])


def point_gm(present: np.ndarray, pred: np.ndarray) -> float:
    """OxUvA MaxGM at ONE operating point. Same formula as presence.sweep, no max over tau: a
    binary channel offers a single point and dressing it up as a maximum would flatter it."""
    pr = 1 - pred.mean()
    tpr = (pred & present).sum() / max(present.sum(), 1)
    tnr = (~pred & ~present).sum() / max((~present).sum(), 1)
    return float(np.sqrt(pr * tpr * (pr * tnr + (1 - pr))))


def score_binary(p: Path) -> dict | None:
    """An arm whose only presence channel is refusing to answer. No conf, so no AUC and no sweep."""
    arm, seq, gt = gt_of(p)
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    present = np.array([g is not None for g in gt])
    if present.all():
        return None
    answered = np.array([rows.get(i, {}).get("box") is not None for i in range(len(gt))])
    if not (~answered).any():
        pass  # never abstains: a legitimate reading (gm collapses), not a missing measurement
    return {"arm": arm, "seq": seq, "gap": int((~present).sum()),
            "gm_point": point_gm(present, answered),
            "cover": float((~answered & ~present).sum() / max((~present).sum(), 1)),
            "false": float((~answered & present).sum() / max((~answered).sum(), 1))}


def score_ref_points(p: Path) -> dict | None:
    """The control at the two deployed thresholds, so G3 compares point against point."""
    arm, seq, gt = gt_of(p)
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf = np.array([rows.get(i, {}).get("conf", None) or np.nan for i in range(len(gt))], float)
    present = np.array([g is not None for g in gt])
    ok = np.isfinite(conf)
    if not ok.any() or present[ok].all():
        return None
    out = {"arm": arm, "seq": seq, "gap": int((~present[ok]).sum())}
    for name, t in (("gm_lo", TAU_LO), ("gm_hi", TAU_HI)):
        out[name] = point_gm(present[ok], conf[ok] >= t)
    return out


def score_combo(p: Path) -> dict | None:
    """G4: do two mediocre verifiers stack? z-score each WITHIN the sequence -- they live on
    different scales and a global standardisation would leak the sequence's own difficulty -- then
    take the min, which is the laziest possible AND of two weak detectors."""
    arm, seq, gt = gt_of(p)
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf = np.array([rows.get(i, {}).get("conf", None) or np.nan for i in range(len(gt))], float)
    cos = np.array([rows.get(i, {}).get("conf_cos", None) or np.nan for i in range(len(gt))], float)
    present = np.array([g is not None for g in gt])
    ok = np.isfinite(conf) & np.isfinite(cos)
    if not ok.any() or present[ok].all():
        return None
    z = lambda v: (v - v.mean()) / (v.std() or 1.0)  # noqa: E731
    both = np.minimum(z(conf[ok]), z(cos[ok]))
    return {"arm": arm, "seq": seq, "combo_auc": roc_auc(present[ok].astype(int), both)}


def paired(a: dict, b: dict, metric: str) -> tuple[int, float, int, float]:
    from scipy.stats import wilcoxon
    common = sorted(set(a) & set(b))
    d = np.array([a[s][metric] - b[s][metric] for s in common], float)
    d = d[np.isfinite(d)]
    if not len(d):
        return 0, float("nan"), 0, 1.0
    p = wilcoxon(d).pvalue if np.any(d) else 1.0
    return len(d), float(np.median(d)), int((d > 0).sum()), float(p)


def verdict_g1(m: float, w: int, n: int, q: float) -> str:
    if abs(m) <= 0.05:
        return "techo sustituto"
    if abs(m) > 0.10 and max(w, n - w) >= 22 and q < 0.05:
        return "ARQUITECTURA"
    return "intermedio"


def by_arm(per: list[dict]) -> dict:
    out: dict = {}
    for r in per:
        out.setdefault(r["arm"], {})[r["seq"]] = r
    return out


def table(per: dict, arms: list[str], metrics: tuple) -> None:
    print(f"    {'brazo':10s}{'n':>4s}{'hueco':>7s}" + "".join(f"{m:>14s}" for m in metrics))
    for a in arms:
        if a not in per:
            print(f"    {a:10s}   -  (sin datos)")
            continue
        v = list(per[a].values())
        gap = int(np.median([r["gap"] for r in v])) if "gap" in v[0] else 0
        print(f"    {a:10s}{len(v):4d}{gap:7d}"
              + "".join(f"{np.nanmedian([r[m] for r in v]):14.3f}" for m in metrics))


def group(title: str, per: dict, arms: list[str], metrics: tuple, ref: str,
          verdict=None) -> None:
    print(f"\n{title}")
    cells, res = [], []
    for a in arms:
        for m in metrics:
            if a in per and ref in per:
                cells.append((a, m))
                res.append(paired(per[a], per[ref], m))
    if not res:
        return print("    (faltan directorios)")
    adj = holm([r[3] for r in res])
    print(f"    {'brazo':10s}{'metrica':>14s}{'n':>4s}{'d mediana':>12s}{'gana':>9s}"
          f"{'p':>10s}{'p Holm':>10s}" + (f"{'veredicto':>17s}" if verdict else ""))
    for (a, m), (n, d, w, p), q in zip(cells, res, adj):
        line = (f"    {a:10s}{m:>14s}{n:4d}{d:+12.3f}{w:5d}/{n:<3d}{p:10.1e}{q:10.1e}")
        print(line + (f"{verdict(d, w, n, q):>17s}" if verdict else ""))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    files = jsons(args.dirs)

    conf_per, bin_per, pt_per, combo_per = [], [], [], []
    for p in files:
        arm, seq, gt = gt_of(p)
        if all(g is not None for g in gt):
            continue  # only the 33 gap sequences carry any presence information at all
        if arm in BIN_ARMS:
            r = score_binary(p)
            if r:
                bin_per.append(r)
            continue
        r = score_one(p, gt)
        if not r:
            continue
        conf_per.append(r)
        for fn, dst in ((score_ref_points, pt_per), (score_combo, combo_per)):
            v = fn(p)
            if v:
                dst.append(v)

    per, pts, combo = by_arm(conf_per), by_arm(pt_per), by_arm(combo_per)
    bins = by_arm(bin_per)

    if args.self_check:
        v = list(per[REF].values())
        got = {m: float(np.nanmedian([r[m] for r in v])) for m in
               ("presence_auc", "f_lt", "maxgm", "cos_auc")}
        assert len(v) == 33, len(v)
        for m, want in (("presence_auc", 0.711), ("f_lt", 0.826), ("maxgm", 0.482),
                        ("cos_auc", 0.714)):
            assert abs(got[m] - want) < 0.005, (m, got[m], want)
        print(f"self-check ok: {REF} sobre {len(v)} secuencias con hueco -- "
              + ", ".join(f"{m} {got[m]:.3f}" for m in got))
        return

    print("niveles (mediana sobre las secuencias con hueco)")
    table(per, [REF] + CONF_ARMS, ("presence_auc", "cos_auc", "f_lt", "maxgm"))

    group("G1  presencia contra asym_b, familia Holm de 4", per, CONF_ARMS,
          ("presence_auc", "cos_auc"), REF, verdict_g1)

    # The directional prediction, and it is NOT one of the four tests: window is asym_s - asym_b,
    # depth is asym_t - asym_s, and the two contrasts share an arm so they are not independent.
    if {"asym_s", "asym_t"} <= set(per):
        win = paired(per["asym_s"], per[REF], "presence_auc")
        dep = paired(per["asym_t"], per["asym_s"], "presence_auc")
        print(f"\n    prediccion direccional (descriptiva, fuera de la familia Holm):"
              f" |ventana| {abs(win[1]):.3f} contra |profundidad| {abs(dep[1]):.3f}"
              f" -> {'ACERTADA' if abs(win[1]) > abs(dep[1]) else 'FALLADA'}")

    group("G2  VOT-LT / OxUvA contra asym_b, familia Holm propia de 4", per, CONF_ARMS,
          ("f_lt", "maxgm"), REF)

    print("\nG3  canal binario de los cv2 (MaxGM de UN punto, no maximo sobre tau)")
    table(bins, BIN_ARMS, ("gm_point", "cover", "false"))
    print("    control en el punto desplegado, para comparar punto contra punto:")
    table(pts, [REF], ("gm_lo", "gm_hi"))
    for a in BIN_ARMS:
        if a in bins and REF in pts:
            for m in ("gm_lo", "gm_hi"):
                common = sorted(set(bins[a]) & set(pts[REF]))
                d = np.array([bins[a][s]["gm_point"] - pts[REF][s][m] for s in common])
                from scipy.stats import wilcoxon
                p = wilcoxon(d).pvalue if np.any(d) else 1.0
                print(f"    {a:10s} contra {REF} en {m:6s} n={len(d):3d} "
                      f"d {np.median(d):+.3f} gana {(d > 0).sum()}/{len(d)} p {p:.1e}")

    print("\nG4  ¿suman los dos verificadores? (descriptiva, señal construida a posteriori)")
    print(f"    {'brazo':10s}{'n':>4s}{'conf':>10s}{'cos':>10s}{'min(z,z)':>11s}{'ganancia':>11s}")
    for a in [REF] + CONF_ARMS:
        if a not in combo:
            continue
        c = np.nanmedian([r["combo_auc"] for r in combo[a].values()])
        v = list(per[a].values())
        b = max(np.nanmedian([r["presence_auc"] for r in v]),
                np.nanmedian([r["cos_auc"] for r in v]))
        print(f"    {a:10s}{len(combo[a]):4d}"
              f"{np.nanmedian([r['presence_auc'] for r in v]):10.3f}"
              f"{np.nanmedian([r['cos_auc'] for r in v]):10.3f}{c:11.3f}{c - b:+11.3f}")


if __name__ == "__main__":
    main()
