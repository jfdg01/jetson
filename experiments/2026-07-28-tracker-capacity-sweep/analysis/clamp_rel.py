#!/usr/bin/env python3
"""Note 55's cut transfers as a number and not as performance. Does normalising the channel fix it?

    analysis/clamp_rel.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check

Pre-registered in notes/PREREG-el-coseno-normalizado-por-su-nivel-reciente.md. The channel here is
`conf_cos / median of the previous 30 values` -- the same trick `deform` plays on area since note 31,
applied to the cosine, because note 55 traced the failures to the cosine living on a per-target
scale. Same frozen label (note 54) and same leave-one-sequence-out threshold code (note 55).

Zero device time.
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
from clamp_gate import MIN, loo  # noqa: E402
from wingrid import holm  # noqa: E402

WIN = 30


def rel(v: np.ndarray) -> np.ndarray:
    """v / median of the previous WIN finite values. NaN until the window fills."""
    out = np.full(len(v), np.nan)
    for i in range(len(v)):
        w = v[max(0, i - WIN):i]
        w = w[np.isfinite(w)]
        if len(w) >= WIN and np.isfinite(v[i]) and np.median(w) > 0:
            out[i] = v[i] / float(np.median(w))
    return out


def frames(cd: Path, bd: Path, seq: str) -> dict:
    gt = data.boxes(seq)
    rc = rows_of(cd, "asym_clamp", seq)
    good, bad = labels(ious(rc, gt), ious(rows_of(bd, "asym_b", seq), gt))
    raw = np.array([rc.get(i, {}).get("conf_cos", np.nan) for i in range(len(gt))], float)
    out = {}
    for k, v in (("raw", raw), ("rel", rel(raw))):
        f = np.isfinite(v)
        out[k] = (v[good & f], v[bad & f])
    out["sin_ventana"] = int((np.isfinite(raw) & ~np.isfinite(rel(raw)) & (good | bad)).sum())
    return out


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    out = {}
    for p in sorted(cd.glob("asym_clamp__*.json")):
        seq = p.name.split("__")[1][:-5]
        if (bd / f"asym_b__{seq}.json").exists():
            out[seq] = frames(cd, bd, seq)
    return out


def self_check(g: dict) -> None:
    assert np.isnan(rel(np.ones(40))[:WIN]).all()
    assert rel(np.ones(40))[WIN] == 1.0
    v = np.concatenate([np.ones(WIN), [0.5]])
    assert rel(v)[WIN] == 0.5
    m = float(np.median([g["raw"][s][1] for s in g["raw"]]))
    f = float(np.median([g["raw"][s][2] for s in g["raw"]]))
    assert abs(m - 0.981) < 0.002 and abs(f - 0.050) < 0.002, (m, f)
    print(f"self-check ok: rel da 1.0 sobre serie constante y 0.5 al partir el valor, y el control "
          f"de conf_cos crudo reproduce la nota 55 (recuperacion {m:.3f}, falsa alarma {f:.3f}).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = build(a.clamp, a.base)
    g = {k: loo({s: res[s][k] for s in res}) for k in ("raw", "rel")}
    if a.self_check:
        self_check(g)

    keep = sorted(set(g["raw"]) & set(g["rel"]))
    lost = sorted(set(g["raw"]) - set(g["rel"]))
    print(f"\nCanal normalizado por su nivel reciente (ventana {WIN}), umbral dejado fuera de la "
          f"secuencia. {len(keep)} secuencias en las dos columnas"
          + (f"; fuera en rel por el minimo {MIN}+{MIN}: {', '.join(lost)}" if lost else "") + ".")
    print(f"    fotogramas etiquetados que pierden la ventana previa: "
          f"{sum(res[s]['sin_ventana'] for s in res)}")

    print("\nFamilia Holm de 2 (N1, N2), pareado contra conf_cos crudo")
    d_rec = np.array([g["rel"][s][1] - g["raw"][s][1] for s in keep])
    d_fa = np.array([g["rel"][s][2] - g["raw"][s][2] for s in keep])
    ps = [float(wilcoxon(d).pvalue) if np.any(d) else 1.0 for d in (d_rec, d_fa)]
    qs = holm(ps)
    tag = "   [DESCRIPTIVO: n < 25]" if len(keep) < 25 else ""
    for i, (d, nom) in enumerate(((d_rec, "recuperacion"), (d_fa, "falsa alarma"))):
        m = float(np.median(d))
        if nom == "recuperacion":
            v = ("normalizar compra recuperacion" if m >= 0.10 and qs[i] < 0.05 else
                 "normalizar cuesta recuperacion" if m <= -0.10 and qs[i] < 0.05 else
                 "no cambia" if abs(m) < 0.05 else "intermedio")
        else:
            v = ("normalizar reduce la falsa alarma" if m <= -0.10 and qs[i] < 0.05 else
                 "normalizar empeora la falsa alarma" if m >= 0.10 and qs[i] < 0.05 else
                 "no cambia" if abs(m) < 0.05 else "intermedio")
        print(f"    N{i + 1}  {nom} rel - crudo  n {len(d):3d}  mediana {m:+.3f}  media {d.mean():+.3f}"
              f"  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}{tag}")

    print("\nDescriptivo, sin p:")
    for k in ("raw", "rel"):
        tau = np.array([g[k][s][0] for s in keep])
        rec = np.array([g[k][s][1] for s in keep])
        fa = np.array([g[k][s][2] for s in keep])
        mal = [s for s in keep if g[k][s][1] < 0.5 or g[k][s][2] > 0.3]
        print(f"    {k:4s}  umbral {tau.min():.3f} a {tau.max():.3f} (mediana {np.median(tau):.3f})"
              f"  recuperacion mediana {np.median(rec):.3f} media {rec.mean():.3f}"
              f"  falsa alarma mediana {np.median(fa):.3f} media {fa.mean():.3f}"
              f"  mal servidas {len(mal)}/{len(keep)}")
    print(f"    {'secuencia':13s} {'rec crudo':>10s} {'rec rel':>8s} {'fa crudo':>9s} {'fa rel':>7s}")
    for s in keep:
        print(f"    {s:13s} {g['raw'][s][1]:10.3f} {g['rel'][s][1]:8.3f} "
              f"{g['raw'][s][2]:9.3f} {g['rel'][s][2]:7.3f}")


if __name__ == "__main__":
    main()
