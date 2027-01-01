#!/usr/bin/env python3
"""Are the two identity channels the same channel, and does combining them cross 0.75?

    analysis/id_combo.py --eval raw/tlp-presence27 --fit raw/asym-lt --self-check

Pre-registered in notes/PREREG-los-dos-canales-son-el-mismo.md. Note 41 found conf_cos (auc_id 0.693)
and box deformation (0.727) both beat conf (0.549) at telling an on-target box from an off-target one,
and neither reached the 0.75 that note's pre-registration set as the bar for building a rule on top.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, spearmanr, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from id_channels import MIN, auc_id, load  # noqa: E402
from presence import roc_auc  # noqa: E402
from wingrid import holm  # noqa: E402

BAR = 0.75  # the absolute level note 41 pre-registered as the minimum to build a rule on


def unit_rank(x: np.ndarray) -> np.ndarray:
    """Ranks scaled to [0, 1]. Constant input -> all 0.5, which carries no information either way."""
    r = rankdata(x)
    return (r - r.min()) / (r.max() - r.min()) if r.max() > r.min() else np.full(len(x), 0.5)


def per_sequence(seqs: dict) -> dict:
    """On the common subset where both channels are defined: their auc_id, the combo's, and their
    Spearman. Both channels oriented so that HIGH means on-target -- deformation is negated."""
    out = {}
    for seq, (conf, cos, df, on, _) in seqs.items():
        ok = np.isfinite(cos) & np.isfinite(df)
        o, c, d = on[ok], cos[ok], -df[ok]
        if o.sum() < MIN or (~o).sum() < MIN:
            out[seq] = {k: float("nan") for k in ("cos", "def", "combo", "best", "rho")}
            continue
        combo = (unit_rank(c) + unit_rank(d)) / 2.0
        a_c, a_d = float(roc_auc(o, c)), float(roc_auc(o, d))
        out[seq] = {"cos": a_c, "def": a_d, "combo": float(roc_auc(o, combo)),
                    "best": max(a_c, a_d), "rho": float(spearmanr(c, d).statistic),
                    "cos41": auc_id(on, cos), "def41": auc_id(on, df, invert=True)}
    return out


def self_check(ev: dict, fit: dict) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit) == 33, len(fit)
    m = float(np.nanmedian([auc_id(on, conf) for conf, _, _, on, _ in ev.values()]))
    assert abs(m - 0.549) < 5e-4, f"auc_id(conf) mediano {m:.3f}, las notas 38 y 41 decian 0.549"
    x = np.arange(10.0)
    assert abs(spearmanr(x, 2 * x + 1).statistic - 1.0) < 1e-12
    o = np.array([0] * 6 + [1] * 6, bool)
    v = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2])
    combo = (unit_rank(v) + unit_rank(v)) / 2.0        # a channel combined with itself
    assert roc_auc(o, combo) == roc_auc(o, v) == 1.0
    assert roc_auc(o, np.full(12, 0.5)) == 0.5
    print(f"self-check ok: n = 27 y 33, auc_id(conf) mediano {m:.3f} como en las notas 38 y 41, "
          "Spearman sintetico 1.0, combo de un canal consigo mismo = su propio AUC, AUC 1.0 y 0.5.")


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

    print("\nTodo sobre el subconjunto comun de fotogramas presentes donde los dos canales estan "
          "definidos.\nLas columnas 41 son los numeros de la nota 41, sobre poblaciones distintas.")
    print(f"\n    {'conjunto':18s} {'n':>4s} {'cos':>7s} {'def':>7s} {'combo':>7s} "
          f"{'rho':>7s} | {'cos41':>7s} {'def41':>7s}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        n = sum(1 for v in per.values() if np.isfinite(v["combo"]))
        print(f"    {label:18s} {n:4d} "
              + " ".join(f"{np.nanmedian([v.get(k, np.nan) for v in per.values()]):>7.3f}"
                         for k in ("cos", "def", "combo", "rho"))
              + " | " + " ".join(f"{np.nanmedian([v.get(k, np.nan) for v in per.values()]):>7.3f}"
                                 for k in ("cos41", "def41")))

    rho = np.array([v["rho"] for v in per_ev.values() if np.isfinite(v["rho"])])
    gain = np.array([v["combo"] - v["best"] for v in per_ev.values() if np.isfinite(v["combo"])])
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for d in (rho, gain)]
    qs = holm(ps)

    print("\nFamilia Holm de 2 (X1, X2), solo sobre TLP")
    for i, (name, d, hi, lo, t_m, t_w) in enumerate((
            ("rho_canales                    ", rho,
             "los dos canales son en buena parte el mismo", "son independientes", 0.30, 0.10),
            ("auc_id(combo) - mejor suelto   ", gain,
             "combinar compra algo", "combinar no compra nada", 0.03, 0.01))):
        m, wins = float(np.median(d)), int((d > 0).sum())
        ok_w = wins >= 19 if i == 1 else True
        v = (hi if m >= t_m and ok_w and qs[i] < 0.05 else lo if abs(m) < t_w else
             ("solapan en parte" if i == 0 else "intermedio"))
        print(f"    X{i + 1}  {name}  n {len(d):3d}  positivo {wins:3d}/{len(d):<3d}  "
              f"mediana {m:+.3f}  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}")

    lvl = float(np.nanmedian([v["combo"] for v in per_ev.values()]))
    print(f"\n    Nivel absoluto: auc_id(combo) mediano en TLP {lvl:.3f}, contra el liston {BAR} "
          f"de la nota 41 -> {'LO CRUZA' if lvl >= BAR else 'NO lo cruza'}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        short = sorted(s for s, v in per.items() if not np.isfinite(v["combo"]))
        if short:
            print(f"    fuera de los minimos de {MIN} en {label}: {', '.join(short)}")

    seq = max((v["combo"] - v["best"], s) for s, v in per_ev.items()
              if np.isfinite(v["combo"]))[1]
    conf, cos, df, on, idx = ev[seq]
    ok = np.isfinite(cos) & np.isfinite(df)
    c, d, o, ix = cos[ok], -df[ok], on[ok], idx[ok]
    combo = (unit_rank(c) + unit_rank(d)) / 2.0
    print(f"\nPara la verificacion visual del §6: {seq} "
          f"(combo {per_ev[seq]['combo']:.3f} contra mejor suelto {per_ev[seq]['best']:.3f})")
    for tag, mask, sign in (("en objetivo, combo mas alto", o, 1.0),
                            ("fuera de objetivo, combo mas bajo", ~o, -1.0)):
        k = int(np.argmax(np.where(mask, sign * combo, -np.inf)))
        print(f"    {tag}: fotograma {int(ix[k])}, combo {combo[k]:.3f}, "
              f"cos {c[k]:+.3f}, deformacion {-d[k]:.3f}")


if __name__ == "__main__":
    main()
