#!/usr/bin/env python3
"""A gate needs a number. Does the number survive leaving its sequence out?

    analysis/clamp_gate.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check

Pre-registered in notes/PREREG-el-umbral-del-coseno-fuera-de-su-secuencia.md. Note 54 measured that
`conf_cos` separates the clamp's derailments with 0.963 AUC and warned that AUC is order, not a cut.
Here the cut is chosen by maximising balanced accuracy on the OTHER labelled sequences and scored
only on the held-out one, so no sequence ever sees its own threshold.

Same frozen label as note 54. Zero device time.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from clamp_derail import labels, ious  # noqa: E402
from clamp_eval import rows_of  # noqa: E402
from wingrid import holm  # noqa: E402

MIN = 5  # same 5+5 minimum the arc uses since note 31


def frames(cd: Path, bd: Path, seq: str) -> tuple[np.ndarray, np.ndarray]:
    """(conf_cos on healthy frames, conf_cos on derailed frames), finite only."""
    gt = data.boxes(seq)
    rc = rows_of(cd, "asym_clamp", seq)
    good, bad = labels(ious(rc, gt), ious(rows_of(bd, "asym_b", seq), gt))
    v = np.array([rc.get(i, {}).get("conf_cos", np.nan) for i in range(len(gt))], float)
    f = np.isfinite(v)
    return v[good & f], v[bad & f]


def cut(ok: np.ndarray, bad: np.ndarray) -> float:
    """Threshold maximising balanced accuracy for the rule `conf_cos <= tau means derailed`."""
    u = np.unique(np.concatenate([ok, bad]))
    # midpoints, not observed values: a cut sitting exactly on a training sample generalises worse,
    # and with two sequences it can land below every derailed value of the held-out one
    cand = np.concatenate([[u[0] - 1e-6], (u[:-1] + u[1:]) / 2, [u[-1] + 1e-6]]) if len(u) > 1 else u
    best, tau = -1.0, float(cand[0])
    for c in cand:
        b = 0.5 * ((bad <= c).mean() + (ok > c).mean())
        if b > best:
            best, tau = b, float(c)
    return tau


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    out = {}
    for p in sorted(cd.glob("asym_clamp__*.json")):
        seq = p.name.split("__")[1][:-5]
        if (bd / f"asym_b__{seq}.json").exists():
            out[seq] = frames(cd, bd, seq)
    return out


def loo(res: dict) -> dict:
    """Per sequence: threshold from the others, recall and false alarm on itself."""
    keep = [s for s in sorted(res) if len(res[s][0]) >= MIN and len(res[s][1]) >= MIN]
    out = {}
    for s in keep:
        ok = np.concatenate([res[q][0] for q in keep if q != s])
        bad = np.concatenate([res[q][1] for q in keep if q != s])
        tau = cut(ok, bad)
        out[s] = (tau, float((res[s][1] <= tau).mean()), float((res[s][0] <= tau).mean()))
    return out


def self_check(res: dict, g: dict) -> None:
    ok = {"a": (np.full(20, 0.9), np.full(20, 0.1)), "b": (np.full(20, 0.8), np.full(20, 0.2))}
    for s, (tau, rec, fa) in loo(ok).items():
        assert rec == 1.0 and fa == 0.0, (s, tau, rec, fa)
    n_ok = sum(len(res[s][0]) for s in res)
    n_bad = sum(len(res[s][1]) for s in res)
    print(f"self-check ok: con separacion perfecta el umbral dejado fuera da recuperacion 1.0 y "
          f"falsa alarma 0.0, y la etiqueta reparte {n_ok} sanos y {n_bad} descarrilados "
          f"(la nota 54 cuenta 19745 y 2123, aqui solo los fotogramas con canal finito).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = build(a.clamp, a.base)
    g = loo(res)
    if a.self_check:
        self_check(res, g)

    rec = np.array([g[s][1] for s in sorted(g)])
    fa = np.array([g[s][2] for s in sorted(g)])
    tau = np.array([g[s][0] for s in sorted(g)])
    print(f"\nUmbral de conf_cos elegido dejando fuera la secuencia, sobre las {len(g)} secuencias "
          "con 5+5. Ninguna ve su propio umbral.")

    print("\nFamilia Holm de 2 (U1, U2), una muestra")
    ps = [float(wilcoxon(rec - 0.80).pvalue), float(wilcoxon(fa - 0.10).pvalue)]
    qs = holm(ps)
    m_r, m_f = float(np.median(rec)), float(np.median(fa))
    v1 = ("la puerta coge el descarrilamiento fuera de su secuencia" if m_r >= 0.80 and qs[0] < 0.05
          else "la puerta no transfiere" if m_r <= 0.50 else "lo coge a medias")
    v2 = ("la puerta no molesta" if m_f <= 0.10 and qs[1] < 0.05
          else "la puerta es inusable" if m_f >= 0.30 else "molesta a medias")
    tag = "   [DESCRIPTIVO: n < 25]" if len(g) < 25 else ""
    print(f"    U1  recuperacion fuera de muestra  n {len(rec):3d}  mediana {m_r:.3f}  "
          f"media {rec.mean():.3f}  p {ps[0]:.1e}  p Holm {qs[0]:.1e}  {v1}{tag}")
    print(f"    U2  falsa alarma fuera de muestra  n {len(fa):3d}  mediana {m_f:.3f}  "
          f"media {fa.mean():.3f}  p {ps[1]:.1e}  p Holm {qs[1]:.1e}  {v2}{tag}")

    print("\nDescriptivo, sin p:")
    print(f"    umbral elegido: minimo {tau.min():.3f}  mediana {np.median(tau):.3f}  "
          f"maximo {tau.max():.3f}")
    print(f"    {'secuencia':13s} {'umbral':>7s} {'recup':>7s} {'falsa':>7s} {'sanos':>6s} {'desc':>5s}")
    for s in sorted(g, key=lambda q: g[q][1]):
        print(f"    {s:13s} {g[s][0]:7.3f} {g[s][1]:7.3f} {g[s][2]:7.3f} "
              f"{len(res[s][0]):6d} {len(res[s][1]):5d}")
    mal = [s for s in g if g[s][1] < 0.5 or g[s][2] > 0.3]
    print(f"    secuencias con recuperacion < 0.5 o falsa alarma > 0.3: {len(mal)}"
          + (f" ({', '.join(sorted(mal))})" if mal else ""))


if __name__ == "__main__":
    main()
