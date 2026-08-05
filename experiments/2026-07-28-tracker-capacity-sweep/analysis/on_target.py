#!/usr/bin/env python3
"""Of the frames the gate scores as a hit today, how many have the box actually on the target?

    analysis/on_target.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-cambiar-el-marcador.md. Note 37 §4 opened one frame -- KinBall1
f2803, labelled PRESENT, called PRESENT, box on a different player -- and the whole 31-37 arc's
scorer counts that as a hit. This audits the scorer instead of proposing another rule.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from presence import roc_auc  # noqa: E402
from presence_band import gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
ON = 0.5      # frozen: the sweep's usual overlap cut, the same note 36 used for ANCLAJE
MIN = 5


def iou(a, b) -> float:
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix)
    return ix / u if u > 0 else 0.0


def sequence(p: Path):
    """Present frames with a box: their conf, their IoU against ground truth, their frame index."""
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf, io, idx = [], [], []
    for i, g in enumerate(gt):
        r = rows.get(i)
        if g is None or r is None or r.get("box") is None:
            continue
        c = r.get("conf")
        if c is None or not np.isfinite(c):
            continue
        conf.append(float(c)), io.append(iou(r["box"], g)), idx.append(i)
    if not conf:
        return None
    return seq, np.array(conf), np.array(io), np.array(idx)


def load(dirs: list[str]) -> dict:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = s[1:]
    return out


def band(dirs: list[str]) -> tuple[float, float]:
    """The deployed recipe re-run on the calibration set, as in note 37 §2: 10th percentile of
    present frames, 95th of absent ones. Needs every frame, not just the present ones, so it does
    its own pass rather than reusing load()."""
    pr, ab = [], []
    for p in jsons(dirs):
        arm, _, gt = gt_of(p)
        if arm != ARM:
            continue
        rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
        c = np.array([rows.get(i, {}).get("conf", None) or np.nan for i in range(len(gt))], float)
        cos = np.array([rows.get(i, {}).get("conf_cos", None) or np.nan for i in range(len(gt))],
                       float)
        g = np.array([x is not None for x in gt])
        ok = np.isfinite(c) & np.isfinite(cos)
        if not ok.any() or g[ok].all():
            continue
        pr.append(c[ok][g[ok]]), ab.append(c[ok][~g[ok]])
    return (float(np.percentile(np.concatenate(pr), 10)),
            float(np.percentile(np.concatenate(ab), 95)))


def per_sequence(seqs: dict, hi: float) -> dict:
    """ACIERTO-HOY = present frame the band decides AND calls present. Since a present frame is
    decided only when conf is outside the band, and calling it present means conf > tau_hi, the
    two conditions collapse to conf > tau_hi."""
    out = {}
    for seq, (conf, io, idx) in seqs.items():
        hit = conf > hi
        on = io >= ON
        out[seq] = {
            "n_hoy": int(hit.sum()),
            "en_objetivo_hoy": float(on[hit].mean()) if hit.any() else float("nan"),
            "iou_hoy": float(np.median(io[hit])) if hit.any() else float("nan"),
            "auc_id": (float(roc_auc(on, conf))
                       if on.sum() >= MIN and (~on).sum() >= MIN else float("nan")),
        }
    return out


def self_check(ev: dict, fit_seqs: dict, per: dict, lo: float, hi: float) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit_seqs) == 33, len(fit_seqs)
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1.0
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0
    conf, io, idx = ev["KinBall1"]
    k = int(np.where(idx == 2803)[0][0])
    assert conf[k] > hi, f"KinBall1 f2803 conf {conf[k]:.3f} no supera tau_hi {hi:.4f}"
    assert io[k] < ON, f"KinBall1 f2803 iou_gt {io[k]:.3f}, la imagen de la nota 37 §4 decia fuera"
    print(f"self-check ok: n = 27 y 33, IoU 1.0/0.0 en el caso sintetico, y KinBall1 f2803 sale "
          f"ACIERTO-HOY con iou_gt {io[k]:.3f}, fuera de objetivo, como en la imagen de la "
          f"nota 37 §4.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()

    lo, hi = band([args.fit])
    fit_seqs, ev = load([args.fit]), load([args.eval])
    per = {"eval": per_sequence(ev, hi), "fit": per_sequence(fit_seqs, hi)}
    if args.self_check:
        self_check(ev, fit_seqs, per["eval"], lo, hi)

    print(f"\nBanda ajustada sobre {Path(args.fit).name}: tau_lo {lo:.4f} tau_hi {hi:.4f}")
    print(f"\nFotogramas PRESENTES que la puerta llama presente (los que hoy cuentan como acierto), "
          f"con IoU contra la verdad fundamental. Corte en objetivo: {ON}")
    print(f"\n    {'conjunto':18s} {'seq':>4s} {'ACIERTO-HOY':>12s} {'en objetivo':>12s} "
          f"{'iou_gt mediano':>15s}")
    for name, seqs in (("eval", ev), ("fit", fit_seqs)):
        allc = np.concatenate([c for c, _, _ in seqs.values()])
        alli = np.concatenate([i for _, i, _ in seqs.values()])
        hit = allc > hi
        label = Path(args.eval if name == "eval" else args.fit).name
        print(f"    {label:18s} {len(seqs):4d} {int(hit.sum()):12d} "
              f"{(alli[hit] >= ON).mean():12.3f} {np.median(alli[hit]):15.3f}")

    from scipy.stats import binomtest, wilcoxon
    p_ev = per["eval"]
    z1 = {s: v for s, v in p_ev.items() if v["n_hoy"] >= MIN}
    wins = sum(1 for v in z1.values() if v["en_objetivo_hoy"] > 0.5)
    p1 = float(binomtest(wins, len(z1), 0.5).pvalue) if z1 else 1.0
    z2 = np.array([v["auc_id"] for v in p_ev.values() if np.isfinite(v["auc_id"])])
    d = z2 - 0.5
    p2 = float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0
    q1, q2 = holm([p1, p2])

    def v1() -> str:
        if wins >= 19 and q1 < 0.05:
            return "el marcador aguanta"
        return "el marcador es ciego" if wins <= 8 else "intermedio"

    def v2() -> str:
        m = float(np.median(d)) if len(d) else float("nan")
        if m >= 0.10 and int((d > 0).sum()) >= 19 and q2 < 0.05:
            return "conf sabe de identidad"
        return "conf es ciega a la identidad" if abs(m) < 0.05 else "intermedio"

    print("\nFamilia Holm de 2 (Z1, Z2), solo sobre TLP")
    print(f"    Z1  en_objetivo_hoy > 0.5   n {len(z1):3d}  {wins:3d}/{len(z1):<3d}  "
          f"mediana {np.nanmedian([v['en_objetivo_hoy'] for v in z1.values()]):.3f}  "
          f"p {p1:.1e}  p Holm {q1:.1e}  {v1()}")
    print(f"    Z2  auc_id - 0.5           n {len(d):3d}  {int((d > 0).sum()):3d}/{len(d):<3d}  "
          f"mediana {np.median(d) if len(d) else float('nan'):+.3f}  "
          f"p {p2:.1e}  p Holm {q2:.1e}  {v2()}")

    short1 = sorted(s for s, v in p_ev.items() if v["n_hoy"] < MIN)
    short2 = sorted(s for s, v in p_ev.items() if not np.isfinite(v["auc_id"]))
    if short1:
        print(f"    fuera de Z1 (menos de {MIN} ACIERTO-HOY): {', '.join(short1)}")
    if short2:
        print(f"    fuera de Z2 (menos de {MIN} en alguna clase): {', '.join(short2)}")

    p_fit = {s: v for s, v in per["fit"].items() if v["n_hoy"] >= MIN}
    a2 = np.array([v["auc_id"] for v in per["fit"].values() if np.isfinite(v["auc_id"])])
    print(f"\nUAV123, mismas columnas y SIN p (descriptivo): n {len(p_fit)}, "
          f"en_objetivo_hoy mediano "
          f"{np.nanmedian([v['en_objetivo_hoy'] for v in p_fit.values()]):.3f}, "
          f"por encima de 0.5 en "
          f"{sum(1 for v in p_fit.values() if v['en_objetivo_hoy'] > 0.5)}/{len(p_fit)}, "
          f"auc_id mediano {np.median(a2) if len(a2) else float('nan'):.3f} sobre n {len(a2)}")

    print("\nPara la verificacion visual del §7 del pre-registro:")
    for label, want_on in (("ACIERTO-HOY fuera de objetivo", False), ("ACIERTO-HOY en objetivo", True)):
        best = None
        for seq, (conf, io, idx) in ev.items():
            m = (conf > hi) & ((io >= ON) == want_on)
            if not m.any():
                continue
            k = int(np.argmax(np.where(m, conf, -np.inf)))
            if best is None or conf[k] > best[1]:
                best = (seq, float(conf[k]), int(idx[k]), float(io[k]))
        print(f"    {label}: " + ("no hay ninguno" if best is None else
              f"{best[0]}, fotograma {best[2]}, conf {best[1]:.3f}, iou_gt {best[3]:.3f}"))


if __name__ == "__main__":
    main()
