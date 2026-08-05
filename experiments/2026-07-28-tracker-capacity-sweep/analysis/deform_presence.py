#!/usr/bin/env python3
"""Does box deformation see PRESENCE, and does it add anything to the cosine?

    analysis/deform_presence.py --eval raw/tlp-presence27 --fit raw/asym-lt --self-check

Pre-registered in notes/PREREG-la-geometria-ve-la-presencia.md. Notes 41 and 42 scored the channels
against identity; the deployed band decides presence, where note 31 §6 already put conf_cos at 0.781
and conf at 0.663 on TLP asym_b. Deformation has never been scored against presence.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from id_channels import deform  # noqa: E402
from id_combo import unit_rank  # noqa: E402
from presence import roc_auc  # noqa: E402
from presence_band import gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
MIN = 5
BAR = 0.781  # auc_pres(conf_cos) on TLP asym_b, note 31 §6 -- the level to beat


def sequence(p: Path):
    """Every frame the tracker answered with a box and finite conf, present or absent."""
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    n = len(gt)
    dfm = deform([rows.get(i, {}).get("box") for i in range(n)])
    conf, cos, df, pres, idx = [], [], [], [], []
    for i in range(n):
        r = rows.get(i)
        if r is None or r.get("box") is None:
            continue
        c, cc = r.get("conf"), r.get("conf_cos")
        if c is None or not np.isfinite(c):
            continue
        conf.append(float(c))
        cos.append(float(cc) if cc is not None else np.nan)
        df.append(-dfm[i])          # oriented so that HIGH means present
        pres.append(gt[i] is not None)
        idx.append(i)
    return (seq, tuple(np.array(x) for x in (conf, cos, df, pres, idx))) if conf else None


def load(dirs: list[str]) -> dict:
    return dict(s for s in (sequence(p) for p in jsons(dirs)) if s)


def auc_pres(pres: np.ndarray, v: np.ndarray) -> float:
    ok = np.isfinite(v)
    p = pres[ok]
    if p.sum() < MIN or (~p).sum() < MIN:
        return float("nan")
    return float(roc_auc(p, v[ok]))


def per_sequence(seqs: dict) -> dict:
    """conf and cos on their own frames (that is note 31's population); deform and combo on the
    common subset where both cos and deform exist, so Y2 compares like with like."""
    out = {}
    for seq, (conf, cos, df, pres, _) in seqs.items():
        both = np.isfinite(cos) & np.isfinite(df)
        row = {"conf": auc_pres(pres, conf), "cos": auc_pres(pres, cos),
               "deform": auc_pres(pres, df), "combo": float("nan"),
               "cos_com": float("nan")}
        p = pres[both]
        if p.sum() >= MIN and (~p).sum() >= MIN:
            combo = (unit_rank(cos[both]) + unit_rank(df[both])) / 2.0
            row["combo"] = float(roc_auc(p, combo))
            row["cos_com"] = float(roc_auc(p, cos[both]))
        out[seq] = row
    return out


def self_check(ev: dict, fit: dict, per: dict) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit) == 33, len(fit)
    for k, want in (("cos", 0.781), ("conf", 0.663)):
        got = float(np.nanmedian([v[k] for v in per.values()]))
        assert abs(got - want) < 5e-4, f"auc_pres({k}) mediano {got:.3f}, la nota 31 §6 decia {want}"
    assert np.nanmax(np.abs(deform([[0, 0, 10, 10]] * 40))) == 0.0
    o = np.array([0] * 4 + [1] * 4, bool)
    assert roc_auc(o, np.arange(8.0)) == 1.0 and roc_auc(o, np.full(8, 0.5)) == 0.5
    print("self-check ok: n = 27 y 33, auc_pres mediano 0.781 para el coseno y 0.663 para el pico "
          "como en la nota 31 §6, deformacion 0.0 para area constante, AUC 1.0 y 0.5.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    fit, ev = load([a.fit]), load([a.eval])
    per_ev, per_fit = per_sequence(ev), per_sequence(fit)
    if a.self_check:
        self_check(ev, fit, per_ev)

    print("\nauc_pres: separa fotogramas PRESENTES de AUSENTES, sobre los que el seguidor contesto "
          "con caja.\n`combo` y `cos comun` van sobre el subconjunto donde el coseno y la "
          "deformacion estan definidos.")
    print(f"\n    {'conjunto':18s} {'n':>4s} {'conf':>7s} {'cos':>7s} {'deform':>7s} "
          f"{'combo':>7s} {'cos comun':>10s}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        n = sum(1 for v in per.values() if np.isfinite(v["combo"]))
        print(f"    {label:18s} {n:4d} "
              + " ".join(f"{np.nanmedian([v[k] for v in per.values()]):>{w}.3f}"
                         for k, w in (("conf", 7), ("cos", 7), ("deform", 7),
                                      ("combo", 7), ("cos_com", 10))))

    pairs = [np.array([v["deform"] - v["cos"] for v in per_ev.values()
                       if np.isfinite(v["deform"]) and np.isfinite(v["cos"])]),
             np.array([v["combo"] - v["cos_com"] for v in per_ev.values()
                       if np.isfinite(v["combo"])])]
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for d in pairs]
    qs = holm(ps)

    print("\nFamilia Holm de 2 (Y1, Y2), solo sobre TLP")
    for i, (name, hi, lo, t_hi, t_lo) in enumerate((
            ("auc_pres(deform) - auc_pres(cos)", "la geometria es mejor sustituto que el coseno",
             "la geometria es peor", 0.05, 0.05),
            ("auc_pres(combo)  - auc_pres(cos)", "la geometria le anade algo al coseno",
             "no le anade nada", 0.03, 0.01))):
        d, m = pairs[i], float(np.median(pairs[i]))
        wins = int((d > 0).sum())
        if m >= t_hi and wins >= 19 and qs[i] < 0.05:
            v = hi
        elif i == 0 and m <= -t_hi:
            v = lo
        elif abs(m) < t_lo:
            v = "empatan" if i == 0 else lo
        else:
            v = "intermedio"
        print(f"    Y{i + 1}  {name}  n {len(d):3d}  gana {wins:3d}/{len(d):<3d}  "
              f"mediana {m:+.3f}  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}")

    lvl = float(np.nanmedian([v["combo"] for v in per_ev.values()]))
    print(f"\n    Nivel absoluto: auc_pres(combo) mediano en TLP {lvl:.3f}, contra el {BAR} del "
          f"coseno en la nota 31 §6 -> {'lo supera' if lvl >= BAR else 'NO lo supera'}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        short = sorted(s for s, v in per.items() if not np.isfinite(v["combo"]))
        if short:
            print(f"    fuera de los minimos de {MIN} en {label}: {', '.join(short)}")

    seq = max((v["deform"], s) for s, v in per_ev.items() if np.isfinite(v["deform"]))[1]
    conf, cos, df, pres, idx = ev[seq]
    print(f"\nPara la verificacion visual del §6: {seq} "
          f"(auc_pres(deform) {per_ev[seq]['deform']:.3f})")
    for tag, mask, sign in (("ausente, mas deformada", ~pres, -1.0),
                            ("presente, sin deformar", pres, 1.0)):
        m = mask & np.isfinite(df)
        k = int(np.argmax(np.where(m, sign * df, -np.inf)))
        print(f"    {tag}: fotograma {int(idx[k])}, deformacion {-df[k]:.3f}, "
              f"conf {conf[k]:.3f}, cos {cos[k]:+.3f}")


if __name__ == "__main__":
    main()
