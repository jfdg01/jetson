#!/usr/bin/env python3
"""Does the geometric channel work once it keeps its sign?

    analysis/signed_geom.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-la-geometria-con-signo.md. Note 46 measured that |log(area/median)|
adds nothing over the cosine (+0.002) and its visual check gave the mechanism: the absolute value
sinks an absent frame and a present one alike. This asks whether the signed channel separates them.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deform_presence  # noqa: E402
import id_channels  # noqa: E402
from deform_gate import LO_P, HI_P  # noqa: E402
from deform_presence import MIN  # noqa: E402
from gate_ablation import bands as bands4, contrast, split_channels  # noqa: E402
from gate_arm_s import load_arm  # noqa: E402
from wingrid import holm  # noqa: E402

RULES = ("R0", "RC", "RD", "RN", "RG", "RS")


def signed(boxes: list) -> np.ndarray:
    """id_channels.deform without the absolute value, negated the same way its caller negates the
    unsigned one -- so deform_presence.sequence() hands back +log(area / median of the previous 30).
    Same window, same NaN mask, same raw frame index (rule 6: the module itself is untouched)."""
    a = np.array([((b[2] - b[0]) * (b[3] - b[1])) if b is not None else np.nan for b in boxes])
    out = np.full(len(a), np.nan)
    for i in range(id_channels.WIN, len(a)):
        prev = a[i - id_channels.WIN:i]
        prev = prev[np.isfinite(prev) & (prev > 0)]
        if len(prev) and np.isfinite(a[i]) and a[i] > 0:
            out[i] = -np.log(a[i] / np.median(prev))
    return out


def load_signed(d: str, arm: str) -> dict:
    old, deform_presence.deform = deform_presence.deform, signed
    try:
        return load_arm(d, arm)
    finally:
        deform_presence.deform = old


def add_signed(ch: dict, raw_sig: dict, stats: dict | None):
    """Graft z(g_sig) onto the note-46 channel dict, matching frames by raw index."""
    col = {}
    for seq, c in ch.items():
        _, _, g, _, idx = raw_sig[seq]
        pos = {int(v): k for k, v in enumerate(idx)}
        col[seq] = np.array([g[pos[int(i)]] for i in c["idx"]])
    if stats is None:
        v = np.concatenate(list(col.values()))
        stats = (float(np.mean(v)), float(np.std(v)))
    for seq, c in ch.items():
        c["RG"] = (col[seq] - stats[0]) / stats[1]
        c["RS"] = c["RC"] + c["RG"]
        c["g_sig"] = col[seq]
    return ch, stats


def bands6(ch_fit: dict, raw_fit: dict) -> dict:
    b = bands4(ch_fit, raw_fit)
    for k in ("RG", "RS"):
        pr = np.concatenate([c[k][c["pres"]] for c in ch_fit.values()])
        ab = np.concatenate([c[k][~c["pres"]] for c in ch_fit.values()])
        b[k] = (float(np.percentile(pr, LO_P)), float(np.percentile(ab, HI_P)))
    return b


def score(ch: dict, b: dict) -> dict:
    from abstention import r0
    return {seq: {k: r0(c["pres"], c[k], *b[k]) for k in RULES}
            for seq, c in ch.items()
            if c["pres"].sum() >= MIN and (~c["pres"]).sum() >= MIN}


def build(fit_dir: str, eval_dir: str, arm: str):
    raw_fit = load_arm(fit_dir, "asym_b")
    ch_fit, st = split_channels(raw_fit)
    ch_fit, st_g = add_signed(ch_fit, load_signed(fit_dir, "asym_b"), None)
    ch_ev, _ = split_channels(load_arm(eval_dir, arm), st)
    ch_ev, _ = add_signed(ch_ev, load_signed(eval_dir, arm), st_g)
    b = bands6(ch_fit, raw_fit)
    return {"ev": score(ch_ev, b), "fit": score(ch_fit, b), "ch": ch_ev, "ch_fit": ch_fit,
            "b": b, "st_g": st_g}


def self_check(res: dict) -> None:
    b = res["asym_b"]["b"]["R0"]
    assert abs(b[0] - 0.3964) < 5e-5 and abs(b[1] - 0.7302) < 5e-5, b
    for a, c, n_want, m_want in (("RN", "RC", 26, 0.002), ("RC", "R0", 25, 0.066)):
        _, d = contrast(res["asym_b"]["ev"], a, c)
        assert len(d) == n_want and abs(float(np.median(d)) - m_want) < 5e-4, (a, len(d),
                                                                              np.median(d))
    # |g_sig| must be the unsigned channel: deform is stored as -|log|, g_sig as +log.
    for seq, c in res["asym_b"]["ch"].items():
        # 1e-5, not exact: |g_sig| and the z-scored unsigned channel tie on the same frames but
        # float rounding splits a handful of those ties, so the rank correlation lands at
        # 0.999996 instead of 1.0. No pair is actually out of order.
        assert abs(float(spearmanr(np.abs(c["g_sig"]), -c["RD"]).statistic) - 1.0) < 1e-5, seq
    x = np.arange(6.0)
    assert abs(spearmanr(x, x).statistic - 1.0) < 1e-12
    print("self-check ok: banda de conf 0.3964 / 0.7302, V1 y V2 de la nota 46 reproducidas "
          "(+0.002 en 26, +0.066 en 25), y |g_sig| ordena igual que el canal sin signo en las 27.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    res = {arm: build(a.fit, a.eval, arm) for arm in ("asym_b", "asym_s")}
    if a.self_check:
        self_check(res)

    b = res["asym_b"]["b"]
    print("\nSeis reglas, la misma receta de percentiles ajustada en asym_b sobre "
          f"{Path(a.fit).name} y congelada. RG = z(g_sig) con signo, RS = RC + RG; las otras cuatro "
          "son las de la nota 46 sin tocar.")
    print("    umbrales: " + "  ".join(f"{k} {b[k][0]:+.3f}/{b[k][1]:+.3f}" for k in RULES))
    st = res["asym_b"]["st_g"]
    print(f"    z de g_sig: media {st[0]:+.4f} desviacion {st[1]:.4f}")

    print(f"\n    {'brazo':8s} {'conjunto':18s} {'regla':6s} {'n':>4s} {'decidido':>10s} "
          f"{'acc_bal':>9s} {'acc_abs':>9s} {'sin acc_bal':>12s}")
    cells = (("asym_b", "ev", Path(a.eval).name), ("asym_s", "ev", Path(a.eval).name),
             ("asym_b", "fit", Path(a.fit).name))
    for arm, key, label in cells:
        for rule in RULES:
            v = [r[rule] for r in res[arm][key].values()]
            print(f"    {arm:8s} {label:18s} {rule:6s} {len(v):4d} "
                  + " ".join(f"{np.nanmedian([x[k] for x in v]):>{w}.3f}"
                             for k, w in (("decidido", 10), ("acc_bal", 9), ("acc_abs", 9)))
                  + f"{sum(1 for x in v if not np.isfinite(x['acc_bal'])):13d}")

    per = res["asym_b"]["ev"]
    pairs = [contrast(per, "RS", "RC"), contrast(per, "RG", "RD")]
    ps = [float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0 for _, d in pairs]
    qs = holm(ps)
    print("\nFamilia Holm de 2 (U1, U3), solo sobre TLP asym_b")
    for i, (name, hi, zero) in enumerate((
            ("acc_bal(RS) - acc_bal(RC)", "el signo rescata la geometria",
             "el signo tampoco: la geometria no entra"),
            ("acc_bal(RG) - acc_bal(RD)", "el canal con signo le gana al canal sin signo",
             "el signo da igual en el canal solo"))):
        _, d = pairs[i]
        m = float(np.median(d))
        side = int((d > 0).sum()) if m >= 0 else int((d < 0).sum())
        if abs(m) >= 0.05 and side >= 19 and qs[i] < 0.05:
            v = f"{hi} (direccion {'a favor' if m > 0 else 'EN CONTRA'})"
        elif abs(m) < 0.02:
            v = zero
        else:
            v = "intermedio"
        print(f"    U{i + 1 if i == 0 else 3}  {name}  n {len(d):3d}  del lado de la mediana "
              f"{side:3d}/{len(d):<3d}  mediana {m:+.3f}  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}")

    _, ds = contrast(res["asym_s"]["ev"], "RS", "RC")
    print(f"        U1 repetido en asym_s, mismas secuencias, fuera de la familia y sin veredicto: "
          f"n {len(ds)}, mediana {float(np.median(ds)):+.3f}")

    print("\nU2 (descriptivo, conteos crudos): secuencias donde la regla se queda sin acc_bal")
    tot = {r: 0 for r in RULES}
    for arm, key, label in cells:
        row = {r: sum(1 for x in res[arm][key].values() if not np.isfinite(x[r]["acc_bal"]))
               for r in RULES}
        n = len(res[arm][key])
        for r in RULES:
            tot[r] += row[r]
        print(f"    {arm:8s} {label:18s} n {n:3d}  "
              + "  ".join(f"{r} {row[r]}" for r in RULES))
    print(f"    {'total':8s} {'':18s} n {sum(len(res[a2][k]) for a2, k, _ in cells):3d}  "
          + "  ".join(f"{r} {tot[r]}" for r in RULES))

    print("\nVerificacion visual del §6: g_sig en los dos fotogramas de Billiards2 de la nota 46")
    c = res["asym_b"]["ch"].get("Billiards2")
    if c is None:
        print("    Billiards2 no esta en el conjunto evaluado")
    else:
        for i in (609, 812):
            k = int(np.argmin(np.abs(c["idx"] - i)))
            print(f"    f{int(c['idx'][k])}  {'presente' if c['pres'][k] else 'ausente '}  "
                  f"g_sig {c['g_sig'][k]:+.3f}  RG {c['RG'][k]:+.3f}  RD {c['RD'][k]:+.3f}  "
                  f"RC {c['RC'][k]:+.3f}  RS {c['RS'][k]:+.3f}")


if __name__ == "__main__":
    main()
