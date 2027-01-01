#!/usr/bin/env python3
"""Does a per-sequence offset, calibrated on the clip's first frames, fix the gate?

    analysis/warm_offset.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-el-umbral-relativo-a-la-secuencia.md. Note 48 measured that the
channels inform (abs(auc-0.5) 0.325 and 0.306) and that the loss is in the wrapper: a global
constant for a magnitude whose level changes from sequence to sequence. The causal version of a
per-sequence threshold is to centre each channel on the median of the clip's first K answered
frames and to drop those K from the evaluation -- which is Part V's premise, the pre-prompt window
is free compute.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abstention import r0  # noqa: E402
from deform_gate import LO_P, HI_P  # noqa: E402
from deform_presence import MIN  # noqa: E402
from gate_arm_s import load_arm  # noqa: E402
from gate_ablation import bands as bands4, split_channels  # noqa: E402
from wingrid import holm  # noqa: E402

K = 100
RULES = ("R0", "RC", "RD", "RCr", "RDr")
CENTRED = {"RCr": "RC", "RDr": "RD"}


def warm(chs: dict, zero: bool = False) -> tuple[dict, dict, list]:
    """Split every sequence at K: the head calibrates the offset, the tail is what gets scored.
    Both the centred and the uncentred rules see the same tail, so the contrast is on the same
    frames. zero=True forces the offset to 0, which is the self-check's control."""
    out, cal, short = {}, {}, []
    for seq, c in chs.items():
        if len(c["pres"]) <= K:
            short.append(seq)
            continue
        head, tail = slice(0, K), slice(K, None)
        off = {k: 0.0 if zero else float(np.median(c[k][head])) for k in CENTRED.values()}
        d = {k: c[k][tail] for k in ("pres", "idx", "R0", "RC", "RD")}
        d.update({k: c[src][tail] - off[src] for k, src in CENTRED.items()})
        out[seq] = d
        cal[seq] = {"off": off, "ausentes_head": int((~c["pres"][head]).sum())}
    return out, cal, short


def bands(ch_fit: dict, anchor: tuple) -> dict:
    """The 10/95 recipe on the calibration set, over the same post-K frames. R0 keeps note 44's
    deployed band, fit over every answered frame -- the written resolution of process failure 12."""
    b = {"R0": anchor}
    for k in RULES:
        if k == "R0":
            continue
        pr = np.concatenate([c[k][c["pres"]] for c in ch_fit.values()])
        ab = np.concatenate([c[k][~c["pres"]] for c in ch_fit.values()])
        b[k] = (float(np.percentile(pr, LO_P)), float(np.percentile(ab, HI_P)))
    return b


def score(chs: dict, b: dict) -> dict:
    return {seq: {k: r0(c["pres"], c[k], *b[k]) for k in RULES}
            for seq, c in chs.items()
            if c["pres"].sum() >= MIN and (~c["pres"]).sum() >= MIN}


def contrast(per: dict, a: str, b: str) -> tuple[list, np.ndarray]:
    ks = [s for s, r in per.items()
          if np.isfinite(r[a]["acc_bal"]) and np.isfinite(r[b]["acc_bal"])]
    return ks, np.array([per[s][a]["acc_bal"] - per[s][b]["acc_bal"] for s in ks])


def build(fit_dir: str, eval_dir: str, arm: str, zero: bool = False):
    fit_raw = load_arm(fit_dir, "asym_b")
    ch_fit_all, stats = split_channels(fit_raw)
    ch_ev_all, _ = split_channels(load_arm(eval_dir, arm), stats)
    anchor = bands4(ch_fit_all, fit_raw)["R0"]
    ch_fit, _, _ = warm(ch_fit_all, zero)
    ch_ev, cal, short = warm(ch_ev_all, zero)
    b = bands(ch_fit, anchor)
    return {"ev": score(ch_ev, b), "fit": score(ch_fit, b), "ch": ch_ev,
            "cal": cal, "short": short, "b": b, "n_all": len(ch_ev_all)}


def self_check(res: dict, fit_dir: str, eval_dir: str) -> None:
    b = res["asym_b"]["b"]["R0"]
    assert abs(b[0] - 0.3964) < 5e-5 and abs(b[1] - 0.7302) < 5e-5, b
    z = build(fit_dir, eval_dir, "asym_b", zero=True)["ev"]
    assert z, "el control con desplazamiento cero se quedo sin secuencias"
    for seq, r in z.items():
        for c, src in CENTRED.items():
            a, e = r[c]["acc_bal"], r[src]["acc_bal"]
            assert (np.isnan(a) and np.isnan(e)) or abs(a - e) < 1e-12, (seq, c, a, e)
    synth = {"x": {"pres": np.ones(K + 10, bool), "idx": np.arange(K + 10),
                   "R0": np.zeros(K + 10), "RC": np.full(K + 10, 3.25),
                   "RD": np.full(K + 10, -1.5)}}
    _, cal, _ = warm(synth)
    assert cal["x"]["off"] == {"RC": 3.25, "RD": -1.5}, cal["x"]["off"]
    print(f"self-check ok: banda de conf {b[0]:.4f} / {b[1]:.4f}, con desplazamiento cero las "
          f"reglas centradas coinciden con las suyas en las {len(z)} secuencias, y el "
          "desplazamiento de un canal constante es su valor.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = {arm: build(a.fit, a.eval, arm) for arm in ("asym_b", "asym_s")}
    if a.self_check:
        self_check(res, a.fit, a.eval)

    print(f"\nCinco reglas sobre los fotogramas posteriores a los K={K} primeros contestados de cada "
          "secuencia. RCr y RDr llevan restada la mediana de su canal sobre esos K. Percentiles "
          f"ajustados en asym_b sobre {Path(a.fit).name} y congelados.")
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
    pairs = [contrast(per, "RCr", "RC"), contrast(per, "RDr", "RD")]
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for _, d in pairs]
    qs = holm(ps)

    print("\nFamilia Holm de 2 (Y1, Y2), solo sobre TLP asym_b")
    for i, (name, cen, plain, canal) in enumerate((
            ("acc_bal(RCr) - acc_bal(RC)", "RCr", "RC", "coseno"),
            ("acc_bal(RDr) - acc_bal(RD)", "RDr", "RD", "geometria"))):
        ks, d = pairs[i]
        m, wins = float(np.median(d)), int((d > 0).sum())
        dec = [float(np.median([per[s][r]["decidido"] for s in ks])) for r in (cen, plain)]
        if m >= 0.05 and qs[i] < 0.05 and dec[0] >= dec[1] - 0.02:
            v = f"centrar en la ventana previa arregla la puerta del {canal}"
        elif m <= -0.05 and qs[i] < 0.05:
            v = f"centrar empeora la puerta del {canal}"
        elif abs(m) < 0.02:
            v = f"centrar da igual en la puerta del {canal}"
        else:
            v = "intermedio"
        print(f"    Y{i + 1}  {name}  n {len(d):3d}  gana {wins:3d}/{len(d):<3d}  mediana {m:+.3f}  "
              f"p {ps[i]:.1e}  p Holm {qs[i]:.1e}  decidido {dec[0]:.3f} vs {dec[1]:.3f}  {v}")

    print("\nDescriptivo, sin p:")
    for arm in ("asym_b", "asym_s"):
        r = res[arm]
        cont = [s for s, c in r["cal"].items() if c["ausentes_head"] > K // 2]
        lost = [s for s in r["cal"] if s not in r["ev"]]
        print(f"    {arm}: {r['n_all']} secuencias, {len(r['short'])} con menos de {K} fotogramas "
              f"contestados, {len(lost)} por debajo del minimo de {MIN}+{MIN} al quitar los "
              f"primeros {K}, {len(cont)} con calibracion contaminada (mas de {K // 2} ausentes "
              f"entre los {K} primeros)")
        for tag, names in (("caen", lost), ("contaminadas", cont)):
            if names:
                print(f"        {tag}: {', '.join(sorted(names))}")

    ks, d = pairs[1]
    if len(d):
        gain, seq = max(zip(d, ks))
        print(f"\n    Donde Y2 mas gana: {seq} ({gain:+.3f}), desplazamiento RD "
              f"{res['asym_b']['cal'][seq]['off']['RD']:+.3f}")


if __name__ == "__main__":
    main()
