#!/usr/bin/env python3
"""What does conf actually see: presence, or how big and easy the object looks?

    analysis/what_conf_sees.py --eval raw/tlp-presence27 --fit raw/asym-lt --self-check

Pre-registered in notes/PREREG-que-mide-conf.md. Note 39 §7 read PolarBear2 f4632 (iou_gt 0.992,
conf 0.379, thrown away by the gate) as "the channel measures appearance difficulty, not presence".
This splits that into two falsifiable cells: does the channel look better once bad boxes are taken
out of the present class (V1), and does conf track the ground-truth area (V2).

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from on_target import ON, iou  # noqa: E402
from presence import roc_auc  # noqa: E402
from presence_band import gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
MIN = 10


def sequence(p: Path):
    """Every frame with a finite-conf box: its conf, whether ground truth exists, the IoU against
    it (0 when absent), the ground-truth area (NaN when absent), and the frame index."""
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf, pres, io, area, idx = [], [], [], [], []
    for i, g in enumerate(gt):
        r = rows.get(i)
        if r is None or r.get("box") is None:
            continue
        c = r.get("conf")
        if c is None or not np.isfinite(c):
            continue
        conf.append(float(c))
        pres.append(g is not None)
        io.append(iou(r["box"], g) if g is not None else 0.0)
        area.append(float((g[2] - g[0]) * (g[3] - g[1])) if g is not None else float("nan"))
        idx.append(i)
    if not conf:
        return None
    return seq, (np.array(conf), np.array(pres), np.array(io), np.array(area), np.array(idx))


def load(dirs: list[str]) -> dict:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = s[1]
    return out


def spearman(x, y) -> float:
    from scipy.stats import spearmanr
    return float(spearmanr(x, y).statistic)


def per_sequence(seqs: dict) -> dict:
    out = {}
    for seq, (conf, pres, io, area, _) in seqs.items():
        good = pres & (io >= ON)      # present AND the tracker was on it
        absent = ~pres
        ok = good.sum() >= MIN and absent.sum() >= MIN
        out[seq] = {
            "n_good": int(good.sum()),
            "n_abs": int(absent.sum()),
            "auc_pres": (float(roc_auc(pres, conf))
                         if ok and pres.sum() >= MIN else float("nan")),
            # same absent frames in both AUCs; only the present class changes
            "auc_pres_bueno": (float(roc_auc(good[good | absent], conf[good | absent]))
                               if ok else float("nan")),
            "rho_area": float(spearman(conf[good], area[good])) if ok else float("nan"),
        }
    return out


def self_check(ev: dict, fit: dict) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit) == 33, len(fit)
    assert roc_auc(np.array([0, 0, 1, 1], bool), np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert roc_auc(np.array([0, 0, 1, 1], bool), np.array([0.5, 0.5, 0.5, 0.5])) == 0.5
    assert abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1.0) < 1e-12
    conf, pres, io, _, idx = ev["PolarBear2"]
    k = int(np.where(idx == 4632)[0][0])
    assert pres[k] and io[k] >= ON and abs(conf[k] - 0.379) < 5e-4, (pres[k], io[k], conf[k])
    print("self-check ok: n = 27 y 33, AUC sintetico 1.0 y 0.5, Spearman sintetico 1.0, y "
          f"PolarBear2 f4632 sigue presente, en objetivo (iou {io[k]:.3f}) y con conf {conf[k]:.3f}.")


def cells(per: dict) -> tuple[dict, np.ndarray, np.ndarray]:
    ok = {s: v for s, v in per.items()
          if np.isfinite(v["auc_pres"]) and np.isfinite(v["auc_pres_bueno"])}
    d = np.array([v["auc_pres_bueno"] - v["auc_pres"] for v in ok.values()])
    rho = np.array([v["rho_area"] for v in per.values() if np.isfinite(v["rho_area"])])
    return ok, d, rho


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    fit, ev = load([a.fit]), load([a.eval])
    if a.self_check:
        self_check(ev, fit)

    per_ev, per_fit = per_sequence(ev), per_sequence(fit)
    ok, d, rho = cells(per_ev)

    print(f"\nCanal `conf` sobre {ARM}. Presente en objetivo = iou_gt >= {ON}. "
          f"Minimo {MIN} presentes en objetivo y {MIN} ausentes por secuencia.")
    print(f"\n    {'conjunto':18s} {'n':>4s} {'auc_pres':>9s} {'auc_bueno':>10s} {'rho_area':>9s}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        o, dd, rr = cells(per)
        print(f"    {label:18s} {len(o):4d} "
              f"{np.nanmedian([v['auc_pres'] for v in o.values()]):9.3f} "
              f"{np.nanmedian([v['auc_pres_bueno'] for v in o.values()]):10.3f} "
              f"{np.median(rr) if len(rr) else float('nan'):9.3f}")

    from scipy.stats import wilcoxon
    p1 = float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0
    p2 = float(wilcoxon(rho).pvalue) if len(rho) and np.any(rho) else 1.0
    q1, q2 = holm([p1, p2])
    m1, m2 = float(np.median(d)), float(np.median(rho))
    up = int((d > 0).sum())

    v1 = ("la calidad de seguimiento estaba penalizando al canal"
          if m1 >= 0.05 and up >= 19 and q1 < 0.05 else
          "el canal no mejora al controlar la caja" if abs(m1) < 0.02 else "intermedio")
    v2 = ("conf mide tamano" if m2 >= 0.30 and q2 < 0.05 else
          "conf no mide tamano" if abs(m2) < 0.10 else "intermedio")

    print("\nFamilia Holm de 2 (V1, V2), solo sobre TLP")
    print(f"    V1  auc_pres_bueno - auc_pres  n {len(d):3d}  sube {up:3d}/{len(d):<3d}  "
          f"mediana {m1:+.3f}  p {p1:.1e}  p Holm {q1:.1e}  {v1}")
    print(f"    V2  rho_area                   n {len(rho):3d}  "
          f"positivo {int((rho > 0).sum()):3d}/{len(rho):<3d}  "
          f"mediana {m2:+.3f}  p {p2:.1e}  p Holm {q2:.1e}  {v2}")
    short = sorted(s for s in per_ev if s not in ok)
    if short:
        print(f"    fuera (menos de {MIN} en alguna clase): {', '.join(short)}")

    best = max((v["rho_area"], s) for s, v in per_ev.items() if np.isfinite(v["rho_area"]))
    seq = best[1]
    conf, pres, io, area, idx = ev[seq]
    good = pres & (io >= ON)
    lo_k = int(np.argmin(np.where(good, conf, np.inf)))
    hi_k = int(np.argmax(np.where(good, conf, -np.inf)))
    print(f"\nPara la verificacion visual del §6: rho_area mas alto = {seq} ({best[0]:.3f})")
    for tag, k in (("conf mas baja", lo_k), ("conf mas alta", hi_k)):
        print(f"    {tag}: fotograma {int(idx[k])}, conf {conf[k]:.3f}, "
              f"area GT {area[k]:.0f} px, iou_gt {io[k]:.3f}")


if __name__ == "__main__":
    main()
