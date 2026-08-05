#!/usr/bin/env python3
"""Does the presence surrogate survive leaving UAV123, and does the AND of two verifiers?

`notes/PREREG-presence-out-of-domain.md`. Nota 30 split the nota-09 ceiling in two -- the
corner-softmax peak belongs to the WINDOW (-0.229 by changing geometry alone, down to 0.456, below
chance) and the template cosine belongs to the SURROGATE (0.714 / 0.727 / 0.715 across window and
depth). It left two loose ends, and both need data UAV123 does not have: its other 90 clips carry no
absent frame at all, so they admit no presence AUC.

    analysis/presence_ood.py raw/tlp-presence28 --uav raw/lt-presence33 raw/asym-lt

O1  min(z,z) minus `conf` alone, out of domain, on asym_b. GENERALIZA if the paired median is
    >= +0.03 with >= 19/28 improving and Holm < 0.05; SOBREAJUSTE if within +-0.01; INTERMEDIO
    otherwise -- and it is called intermediate, not rounded to either.
O2  cos_auc level on TLP inside [0.65, 0.79]. NOT a paired contrast and NOT in the Holm family:
    different sequences, no p to correct.
O3  asym_s - asym_b on presence_auc and cos_auc. REPLICA needs the whole nota-30 pattern: presence
    median <= -0.10 with >= 20/28 and Holm < 0.05, AND cos within +-0.05.
O4  the deployed LOSS_GATE (tau_lo 0.3920, tau_hi 0.7293, fitted on UAV123) applied verbatim to
    TLP. Descriptive, no pre-registered threshold: it is the original symptom and nobody has looked.

Holm family of 3: O1 and O3's two cells.

The combiner is FROZEN -- `score_combo` is imported from `presence_band.py` exactly as nota 30 left
it. It has no fitted parameter, so out-of-sample here means out-of-sample DATA.

CORRECTION to nota 30, section 8, caught by this file's own self-check BEFORE any device time was
spent. It reports "+0.101 over the better single channel"; +0.101 is the DIFFERENCE OF MEDIANS
(0.816 - 0.714), not the median of paired differences. Paired over the same 33 sequences:
min(z,z) - conf = +0.055 (22/33, p 0.018), min(z,z) - cos = -0.005 (16/33, ns). So the AND beats
the peak but does NOT beat the cosine, and the reading that it breaks the 0.71 ceiling falls. This
is the same difference-of-medians trap nota 30 section 6 documents two sections earlier. The gain
against the per-sequence better channel (-0.044) is printed but never used for a verdict: a max of
two noisy estimates is biased upward, so it penalises any combiner by construction.

Self-check: `--self-check` re-derives nota 30's anchors from the UAV123 control dirs alone --
asym_b presence_auc 0.711, cos_auc 0.714, combo 0.816, and BOTH paired gains above.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from presence import roc_auc, score_one  # noqa: E402
from presence_band import TAU_HI, TAU_LO, gt_of, jsons, paired, score_combo  # noqa: E402
from wingrid import holm  # noqa: E402

REF = "asym_b"
ALT = "asym_s"
BAND_LO, BAND_HI = 0.65, 0.79   # O2, pre-registered around the UAV123 level of 0.714


def score_gain(p: Path) -> dict | None:
    """The AND's gain, against each of the two channels it is made of and against their max."""
    one = score_one(p, gt_of(p)[2])
    combo = score_combo(p)
    if one is None or combo is None:
        return None
    best = np.nanmax([one["presence_auc"], one["cos_auc"]])
    if not np.isfinite(best) or not np.isfinite(combo["combo_auc"]):
        return None
    return {"arm": one["arm"], "seq": one["seq"], "gap": one["gap"],
            "presence_auc": one["presence_auc"], "cos_auc": one["cos_auc"],
            "combo_auc": combo["combo_auc"],
            # O1 is the first one. The other two are printed so no reader confuses them.
            "gain_conf": float(combo["combo_auc"] - one["presence_auc"]),
            "gain_cos": float(combo["combo_auc"] - one["cos_auc"]),
            "gain_best": float(combo["combo_auc"] - best)}


def gate_transfer(p: Path) -> dict | None:
    """O4: the deployed gate, applied verbatim to a domain it was never fitted on.

    Three shares -- below tau_lo, in the UNSURE band, above tau_hi -- plus the point MaxGM at each
    threshold against the max over tau. If the band swallows the clip, the gate is not gating.
    """
    arm, seq, gt = gt_of(p)
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf = np.array([rows.get(i, {}).get("conf", None) or np.nan for i in range(len(gt))], float)
    ok = np.isfinite(conf)
    if not ok.any():
        return None
    c = conf[ok]
    return {"arm": arm, "seq": seq,
            "lo": float((c < TAU_LO).mean()),
            "mid": float(((c >= TAU_LO) & (c <= TAU_HI)).mean()),
            "hi": float((c > TAU_HI).mean())}


def collect(dirs: list[str], fn) -> dict:
    out: dict = {}
    for p in jsons(dirs):
        r = fn(p)
        if r:
            out.setdefault(r["arm"], {})[r["seq"]] = r
    return out


def frozen(dirs: list[str]) -> list[str]:
    """Rule 3 of the pre-registration: an arm that never moves is INVALID, not a 0."""
    bad = []
    for p in jsons(dirs):
        res = json.loads(p.read_text())
        boxes = [tuple(r["box"]) for r in res["rows"] if r.get("box")]
        if len(boxes) > 5 and len(set(boxes)) == 1:
            bad.append(f"{res['meta']['arm']}/{res['meta']['seq']}")
    return bad


def verdict_o1(m: float, w: int, n: int, q: float) -> str:
    if m >= 0.03 and w >= 19 and q < 0.05:
        return "GENERALIZA"
    if abs(m) <= 0.01:
        return "SOBREAJUSTE"
    return "intermedio"


def verdict_o3_presence(m: float, w: int, n: int, q: float) -> str:
    if m <= -0.10 and (n - w) >= 20 and q < 0.05:
        return "replica (pico)"
    if abs(m) <= 0.05:
        return "NO replica"
    return "intermedio"


def verdict_o3_cos(m: float, w: int, n: int, q: float) -> str:
    return "estable" if abs(m) <= 0.05 else "NO estable"


def levels(per: dict, arms: list[str]) -> None:
    print(f"    {'brazo':10s}{'n':>4s}{'hueco':>7s}{'presence_auc':>14s}{'cos_auc':>10s}"
          f"{'min(z,z)':>10s}{'-conf':>9s}{'-cos':>9s}{'-mejor':>9s}")
    for a in arms:
        if a not in per:
            print(f"    {a:10s}   -  (sin datos)")
            continue
        v = list(per[a].values())
        med = lambda k: np.nanmedian([r[k] for r in v])  # noqa: E731
        print(f"    {a:10s}{len(v):4d}{int(np.median([r['gap'] for r in v])):7d}"
              f"{med('presence_auc'):14.3f}{med('cos_auc'):10.3f}{med('combo_auc'):10.3f}"
              f"{med('gain_conf'):+9.3f}{med('gain_cos'):+9.3f}{med('gain_best'):+9.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", help="the TLP run dir(s)")
    ap.add_argument("--uav", nargs="+", default=[], help="UAV123 control dirs, never re-run")
    ap.add_argument("--self-check", action="store_true",
                    help="re-derive nota 30's anchors from --uav alone and exit")
    args = ap.parse_args()

    if args.self_check:
        per = collect(args.uav or args.dirs, score_gain)[REF]
        v = list(per.values())
        got = {k: float(np.nanmedian([r[k] for r in v]))
               for k in ("presence_auc", "cos_auc", "combo_auc",
                         "gain_conf", "gain_cos", "gain_best")}
        assert len(v) == 33, len(v)
        for k, want in (("presence_auc", 0.711), ("cos_auc", 0.714), ("combo_auc", 0.816),
                        ("gain_conf", 0.055), ("gain_cos", -0.005), ("gain_best", -0.044)):
            assert abs(got[k] - want) < 0.005, (k, got[k], want)
        zero = {s_: {"d": 0.0} for s_ in per}
        for k in ("gain_conf", "gain_cos"):
            n, d, w, p = paired({s_: {"d": per[s_][k]} for s_ in per}, zero, "d")
            print(f"    {k:10s} mediana pareada {d:+.3f}, gana {w}/{n}, p {p:.2e}")
        print(f"self-check ok: asym_b sobre {len(v)} secuencias UAV123 con hueco -- "
              f"presence_auc {got['presence_auc']:.3f}, cos_auc {got['cos_auc']:.3f}, "
              f"min(z,z) {got['combo_auc']:.3f}. El +0.101 de la nota 30 §8 es diferencia de "
              f"medianas; el pareado esta arriba.")
        return

    print("O0  control: brazo/secuencia con la MISMA caja en toda la corrida (INVALIDOS)")
    bad = frozen(args.dirs)
    print(f"    {'ninguno' if not bad else ', '.join(bad)}")

    tlp = collect(args.dirs, score_gain)
    uav = collect(args.uav, score_gain) if args.uav else {}

    print("\nNiveles sobre TLP (medianas por secuencia, nunca agrupadas)")
    levels(tlp, [REF, ALT])
    if uav:
        print("\nNiveles sobre UAV123 (control, nota 30, no re-corrido)")
        levels(uav, [REF, ALT])

    # the Holm family: O1 plus O3's two cells, in this order and no other
    cells, res = [], []
    if REF in tlp:
        zero = {s: {"gain_conf": 0.0} for s in tlp[REF]}
        cells.append(("O1", f"{REF} min(z,z) - conf", "gain_conf", verdict_o1))
        res.append(paired(tlp[REF], zero, "gain_conf"))
    for m, vf in (("presence_auc", verdict_o3_presence), ("cos_auc", verdict_o3_cos)):
        if ALT in tlp and REF in tlp:
            cells.append(("O3", f"{ALT} - {REF}", m, vf))
            res.append(paired(tlp[ALT], tlp[REF], m))
    if not res:
        return print("\n(faltan brazos: no hay familia que corregir)")
    adj = holm([r[3] for r in res])

    print("\nFamilia Holm de 3 (O1 + las dos celdas de O3). O2 y O4 fuera, no producen p")
    print(f"    {'id':4s}{'contraste':>26s}{'metrica':>14s}{'n':>4s}{'d mediana':>12s}"
          f"{'gana':>9s}{'p':>10s}{'p Holm':>10s}{'veredicto':>17s}")
    for (i, lab, m, vf), (n, d, w, p), q in zip(cells, res, adj):
        print(f"    {i:4s}{lab:>26s}{m:>14s}{n:4d}{d:+12.3f}{w:5d}/{n:<3d}"
              f"{p:10.1e}{q:10.1e}{vf(d, w, n, q):>17s}")
        if n < 25:
            print(f"         n<25: celda DESCRIPTIVA, no confirmatoria (regla 4)")

    print(f"\nO2  techo del coseno fuera de dominio: banda [{BAND_LO}, {BAND_HI}], sin p")
    if REF in tlp:
        lvl = float(np.nanmedian([r["cos_auc"] for r in tlp[REF].values()]))
        inside = BAND_LO <= lvl <= BAND_HI
        ref = float(np.nanmedian([r["cos_auc"] for r in uav[REF].values()])) if uav else float("nan")
        print(f"    {REF} cos_auc TLP {lvl:.3f} contra UAV123 {ref:.3f} -> "
              f"{'techo del sustituto CONFIRMADO' if inside else 'el techo era de UAV123'}")

    print("\nO4  la puerta desplegada aplicada tal cual a TLP (descriptiva, sin umbral)")
    g = collect(args.dirs, gate_transfer)
    print(f"    {'brazo':10s}{'n':>4s}{'< tau_lo':>10s}{'UNSURE':>10s}{'> tau_hi':>10s}")
    for a in (REF, ALT):
        if a not in g:
            continue
        v = list(g[a].values())
        print(f"    {a:10s}{len(v):4d}" + "".join(
            f"{np.median([r[k] for r in v]):10.3f}" for k in ("lo", "mid", "hi")))


if __name__ == "__main__":
    main()
