#!/usr/bin/env python3
"""Note 56 says the raw cosine and the normalised one fail on different sequences. Does OR help?

    analysis/clamp_or.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check

Pre-registered in notes/PREREG-la-puerta-doble.md. Frozen label (note 54), leave-one-sequence-out
thresholds (note 55), both channels (note 56). Only frames where BOTH channels are finite take part,
and the raw control is recomputed on that same subset so the comparison stays paired.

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
from clamp_gate import MIN, cut  # noqa: E402
from clamp_rel import rel  # noqa: E402
from wingrid import holm  # noqa: E402


def frames(cd: Path, bd: Path, seq: str) -> dict:
    """Per sequence: the two channels on healthy and on derailed frames, common subset only."""
    gt = data.boxes(seq)
    rc = rows_of(cd, "asym_clamp", seq)
    good, bad = labels(ious(rc, gt), ious(rows_of(bd, "asym_b", seq), gt))
    raw = np.array([rc.get(i, {}).get("conf_cos", np.nan) for i in range(len(gt))], float)
    r = rel(raw)
    f = np.isfinite(raw) & np.isfinite(r)
    return {"ok": (raw[good & f], r[good & f]), "bad": (raw[bad & f], r[bad & f])}


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    out = {}
    for p in sorted(cd.glob("asym_clamp__*.json")):
        seq = p.name.split("__")[1][:-5]
        if (bd / f"asym_b__{seq}.json").exists():
            out[seq] = frames(cd, bd, seq)
    return out


def gates(res: dict) -> dict:
    """Leave-one-sequence-out: both thresholds from the others, three gates scored on the held-out."""
    keep = [s for s in sorted(res) if len(res[s]["ok"][0]) >= MIN and len(res[s]["bad"][0]) >= MIN]
    out = {}
    for s in keep:
        tr = cut(np.concatenate([res[q]["ok"][0] for q in keep if q != s]),
                 np.concatenate([res[q]["bad"][0] for q in keep if q != s]))
        tn = cut(np.concatenate([res[q]["ok"][1] for q in keep if q != s]),
                 np.concatenate([res[q]["bad"][1] for q in keep if q != s]))
        f = {}
        for k, (a, b) in (("raw", (res[s]["bad"][0] <= tr, res[s]["ok"][0] <= tr)),
                          ("rel", (res[s]["bad"][1] <= tn, res[s]["ok"][1] <= tn)),
                          ("or", ((res[s]["bad"][0] <= tr) | (res[s]["bad"][1] <= tn),
                                  (res[s]["ok"][0] <= tr) | (res[s]["ok"][1] <= tn)))):
            f[k] = (float(a.mean()), float(b.mean()))
        f["tau"] = (tr, tn)
        out[s] = f
    return out


def self_check(g: dict) -> None:
    for s, f in g.items():
        # a disjunction can only add alarms: recall cannot drop and false alarm cannot improve
        assert f["or"][0] >= max(f["raw"][0], f["rel"][0]) - 1e-12, (s, f)
        assert f["or"][1] >= max(f["raw"][1], f["rel"][1]) - 1e-12, (s, f)
    print(f"self-check ok: en las {len(g)} secuencias la disyuncion nunca baja la recuperacion ni "
          "mejora la falsa alarma, que es lo unico que puede hacer por construccion.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    g = gates(build(a.clamp, a.base))
    if a.self_check:
        self_check(g)
    keep = sorted(g)

    print(f"\nPuerta doble sobre las {len(keep)} secuencias con 5+5 en el subconjunto con los dos "
          "canales finitos. Los dos umbrales salen de las otras secuencias.")

    print("\nFamilia Holm de 2 (O1, O2), pareado contra el crudo en el mismo subconjunto")
    d_rec = np.array([g[s]["or"][0] - g[s]["raw"][0] for s in keep])
    d_fa = np.array([g[s]["or"][1] - g[s]["raw"][1] for s in keep])
    ps = [float(wilcoxon(d).pvalue) if np.any(d) else 1.0 for d in (d_rec, d_fa)]
    qs = holm(ps)
    tag = "   [DESCRIPTIVO: n < 25]" if len(keep) < 25 else ""
    for i, (d, nom) in enumerate(((d_rec, "recuperacion"), (d_fa, "falsa alarma"))):
        m = float(np.median(d))
        if nom == "recuperacion":
            v = ("la puerta doble compra recuperacion" if m >= 0.10 and qs[i] < 0.05 else
                 "la puerta doble cuesta recuperacion" if m <= -0.10 and qs[i] < 0.05 else
                 "no cambia" if abs(m) < 0.05 else "intermedio")
        else:
            v = ("la puerta doble reduce la falsa alarma" if m <= -0.05 and qs[i] < 0.05 else
                 "la puerta doble empeora la falsa alarma" if m >= 0.10 and qs[i] < 0.05 else
                 "no cambia" if abs(m) < 0.05 else "intermedio")
        print(f"    O{i + 1}  {nom} or - crudo  n {len(d):3d}  mediana {m:+.3f}  media {d.mean():+.3f}"
              f"  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}{tag}")

    print("\nDescriptivo, sin p:")
    for k in ("raw", "rel", "or"):
        rec = np.array([g[s][k][0] for s in keep])
        fa = np.array([g[s][k][1] for s in keep])
        mal = [s for s in keep if g[s][k][0] < 0.5 or g[s][k][1] > 0.3]
        print(f"    {k:4s}  recuperacion mediana {np.median(rec):.3f} media {rec.mean():.3f}"
              f"  falsa alarma mediana {np.median(fa):.3f} media {fa.mean():.3f}"
              f"  mal servidas {len(mal)}/{len(keep)}")
    print(f"    {'secuencia':13s} " + " ".join(f"{k + ' rec':>9s} {k + ' fa':>8s}"
                                               for k in ("raw", "rel", "or")))
    for s in keep:
        print(f"    {s:13s} " + " ".join(f"{g[s][k][0]:9.3f} {g[s][k][1]:8.3f}"
                                         for k in ("raw", "rel", "or")))


if __name__ == "__main__":
    main()
