#!/usr/bin/env python3
"""Does the gate need the geometry, or is the cosine enough?

    analysis/gate_ablation.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-la-ablacion-de-la-puerta.md. Notes 44 and 45 scored s_nuevo against
conf, never against z(conf_cos) alone. Deformation costs something real -- it does not exist in the
first 30 frames -- so if the cosine alone buys the same, the deployable rule is the cosine.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abstention import bal, r0  # noqa: E402
from deform_gate import LO_P, HI_P, channels  # noqa: E402
from deform_presence import MIN  # noqa: E402
from gate_arm_s import load_arm  # noqa: E402
from wingrid import holm  # noqa: E402

RULES = ("R0", "RC", "RD", "RN")


def split_channels(seqs: dict, stats: dict | None = None):
    """Like deform_gate.channels() but keeping the two z's apart, so RC and RD can be scored on
    their own. Same frames, same stats, same restriction."""
    keep = {}
    for seq, (conf, cos, df, pres, idx) in seqs.items():
        ok = np.isfinite(cos) & np.isfinite(df) & np.isfinite(conf)
        keep[seq] = (pres[ok], conf[ok], cos[ok], df[ok], idx[ok])
    if stats is None:
        stats = {k: (float(np.mean(v)), float(np.std(v)))
                 for k, v in (("cos", np.concatenate([v[2] for v in keep.values()])),
                              ("def", np.concatenate([v[3] for v in keep.values()])))}
    out = {}
    for seq, (pres, conf, cos, df, idx) in keep.items():
        zc = (cos - stats["cos"][0]) / stats["cos"][1]
        zd = (df - stats["def"][0]) / stats["def"][1]
        out[seq] = {"pres": pres, "idx": idx,
                    "R0": conf, "RC": zc, "RD": zd, "RN": zc + zd}
    return out, stats


def bands(chs: dict, raw_fit: dict) -> dict:
    """The 10/95 recipe per rule, on the calibration set. R0's band is note 44's deployed one --
    fit over EVERY answered frame, not the restricted population -- because that is the written
    resolution of process failure 12 (§2 of PREREG-la-puerta-en-el-otro-brazo). The other three
    can only be fit where their channels exist."""
    b = {}
    for k in RULES:
        cols = ([(np.array(p, bool), c) for c, _, _, p, _ in raw_fit.values()] if k == "R0"
                else [(c["pres"], c[k]) for c in chs.values()])
        pr = np.concatenate([v[p] for p, v in cols])
        ab = np.concatenate([v[~p] for p, v in cols])
        b[k] = (float(np.percentile(pr, LO_P)), float(np.percentile(ab, HI_P)))
    return b


def score(chs: dict, b: dict) -> dict:
    out = {}
    for seq, c in chs.items():
        if c["pres"].sum() < MIN or (~c["pres"]).sum() < MIN:
            continue
        out[seq] = {k: r0(c["pres"], c[k], *b[k]) for k in RULES}
    return out


def contrast(per: dict, a: str, b: str) -> tuple[list, np.ndarray]:
    ks = [s for s, r in per.items()
          if np.isfinite(r[a]["acc_bal"]) and np.isfinite(r[b]["acc_bal"])]
    return ks, np.array([per[s][a]["acc_bal"] - per[s][b]["acc_bal"] for s in ks])


def build(fit_dir: str, eval_dir: str, arm: str):
    fit_raw = load_arm(fit_dir, "asym_b")
    ch_fit, stats = split_channels(fit_raw)
    ch_ev, _ = split_channels(load_arm(eval_dir, arm), stats)
    b = bands(ch_fit, fit_raw)
    return {"ev": score(ch_ev, b), "fit": score(ch_fit, b), "ch": ch_ev, "b": b, "stats": stats}


def self_check(res: dict) -> None:
    b = res["asym_b"]["b"]["R0"]
    assert abs(b[0] - 0.3964) < 5e-5 and abs(b[1] - 0.7302) < 5e-5, b
    for arm, n_want, m_want, w_want in (("asym_b", 26, 0.092, 19), ("asym_s", 27, 0.120, 19)):
        ks, d = contrast(res[arm]["ev"], "RN", "R0")
        assert len(d) == n_want and abs(float(np.median(d)) - m_want) < 5e-4, (arm, len(d),
                                                                              np.median(d))
        assert int((d > 0).sum()) == w_want, (arm, int((d > 0).sum()))
    _, same = contrast(res["asym_b"]["ev"], "RN", "RN")
    assert len(same) == 27 and not np.any(same)
    p = np.array([True, True, False, False])
    got = bal(p, p, np.ones(4, bool))
    assert got["decidido"] == 1.0 and got["acc_bal"] == 1.0
    print("self-check ok: banda de conf 0.3964 / 0.7302, RN - R0 reproduce la nota 44 (n 26, "
          "+0.092, gana 19) y la nota 45 (n 27, +0.120, gana 19), y una regla contra si misma da 0.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = {arm: build(a.fit, a.eval, arm) for arm in ("asym_b", "asym_s")}
    if a.self_check:
        self_check(res)

    print("\nCuatro reglas, la misma receta de percentiles ajustada en asym_b sobre "
          f"{Path(a.fit).name} y congelada. R0 = conf (la banda desplegada), RC = z(conf_cos), "
          "RD = z(deform), RN = RC + RD.")
    b = res["asym_b"]["b"]
    print("    umbrales: " + "  ".join(f"{k} {b[k][0]:+.3f}/{b[k][1]:+.3f}" for k in RULES))

    print(f"\n    {'brazo':8s} {'conjunto':18s} {'regla':6s} {'n':>4s} {'decidido':>10s} "
          f"{'acc_bal':>9s} {'acc_abs':>9s} {'sin acc_bal':>12s}")
    for arm, key, label in (("asym_b", "ev", Path(a.eval).name),
                            ("asym_s", "ev", Path(a.eval).name),
                            ("asym_b", "fit", Path(a.fit).name)):
        for rule in RULES:
            v = [r[rule] for r in res[arm][key].values()]
            print(f"    {arm:8s} {label:18s} {rule:6s} {len(v):4d} "
                  + " ".join(f"{np.nanmedian([x[k] for x in v]):>{w}.3f}"
                             for k, w in (("decidido", 10), ("acc_bal", 9), ("acc_abs", 9)))
                  + f"{sum(1 for x in v if not np.isfinite(x['acc_bal'])):13d}")

    per = res["asym_b"]["ev"]
    pairs = [contrast(per, "RN", "RC"), contrast(per, "RC", "R0")]
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for _, d in pairs]
    qs = holm(ps)

    print("\nFamilia Holm de 2 (V1, V2), solo sobre TLP asym_b")
    for i, (name, hi, lo, zero) in enumerate((
            ("acc_bal(RN) - acc_bal(RC)", "la geometria hace falta", "la geometria estorba",
             "la geometria no hace falta: basta el coseno"),
            ("acc_bal(RC) - acc_bal(R0)", "el coseno solo ya le gana a la banda desplegada",
             "el coseno solo es peor que la banda", "el coseno solo no compra nada"))):
        ks, d = pairs[i]
        m, wins = float(np.median(d)), int((d > 0).sum())
        if m >= 0.05 and wins >= 19 and qs[i] < 0.05:
            v = hi
        elif m <= -0.05:
            v = lo
        elif abs(m) < 0.02:
            v = zero
        else:
            v = "intermedio"
        print(f"    V{i + 1}  {name}  n {len(d):3d}  gana {wins:3d}/{len(d):<3d}  mediana {m:+.3f}  "
              f"p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}")

    ks_s, d_s = contrast(res["asym_s"]["ev"], "RN", "RC")
    print(f"        V1 repetido en asym_s, mismas secuencias, fuera de la familia y sin veredicto: "
          f"n {len(d_s)}, mediana {float(np.median(d_s)):+.3f}, gana {int((d_s > 0).sum())}")

    ks, d = pairs[0]
    order = sorted(zip(d, ks), reverse=True)
    print("\nPara la verificacion visual del §6 (asym_b), donde V1 es mayor y menor:")
    for gain, seq in (order[0], order[-1]):
        c = res["asym_b"]["ch"][seq]
        rn_ok = ((c["RN"] > b["RN"][1]) == c["pres"]) & ((c["RN"] < b["RN"][0]) | (c["RN"] > b["RN"][1]))
        rc_dec = (c["RC"] < b["RC"][0]) | (c["RC"] > b["RC"][1])
        rc_ok = ((c["RC"] > b["RC"][1]) == c["pres"]) & rc_dec
        print(f"    {seq} (V1 {gain:+.3f})")
        for tag, mask in (("RN acierta y RC no", rn_ok & ~rc_ok),
                          ("RC acierta y RN no", rc_ok & ~rn_ok)):
            if not mask.any():
                print(f"        {tag}: ninguno")
                continue
            k = int(np.argmax(np.where(mask, np.abs(c["RN"]), -np.inf)))
            print(f"        {tag}: fotograma {int(c['idx'][k])}, "
                  f"{'presente' if c['pres'][k] else 'ausente'}, "
                  f"RN {c['RN'][k]:+.3f}, RC {c['RC'][k]:+.3f}, RD {c['RD'][k]:+.3f}")


if __name__ == "__main__":
    main()
