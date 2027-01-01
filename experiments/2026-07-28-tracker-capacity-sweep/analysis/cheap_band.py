#!/usr/bin/env python3
"""Below 33 ms, is "a cheap tracker" a family or is it AsymTrack-B?

`notes/PREREG-cheap-family-span.md`. The campaign recommends `asym_b` because it is the only arm
that leaves the paced regime at 30 fps, and that recommendation rests on n=1 architectures: under
100 ms the catalogue has two points and the second is the first with a re-detector on top.

    analysis/cheap_band.py raw/cheap-unpaced raw/cheap-30 raw/cheap-120 \
        raw/asym-repro raw/paced-family-30 raw/paced-family-120

H1  X - asym_b, four arms x {unpaced, paced 30 ZOH}, one Holm family of 8. Band is NARROW if
    every |median| <= 0.05, FALSIFIED if any cell exceeds 0.10 with >= 20/30 in one direction
    and Holm < 0.05, INTERMEDIATE in between -- and it is called intermediate, not rounded.
H2  paced 30 ZOH - unpaced, per arm, own Holm family of 4. Anchor: `asym_b` is -0.014.
H3  the note-28 fit `mIoU = +0.101*log(rate) + 0.433` predicted out of sample at 120 fps, where
    these arms sit at rates 0.29-0.79 and the fit has never had a point.
H4  loss channel: fraction of `box=None`, and whether the Nones land on GT gaps or on frames
    where the target was there.

The control comes from dirs already on disk, never re-run (nota 26 section 5 measured
between-session reproducibility at rho 0.995/0.999). `asym-repro` holds all 123 UAV123 clips; the
pairing takes the 30 in common, which is why every n below must print 30.

Self-check: `--self-check` re-derives the pre-registration's own anchors from the control dirs
alone -- `asym_b` unpaced median 0.687 over the 30 clips, paced-30 median 0.673.

CORRECTION to the pre-registration, section 5, H2. It anchors on "`asym_b` vale 0.673 pausado
contra 0.687 sin pausar, o sea -0.014" while defining the test as paired Wilcoxon. Those are two
different statistics: -0.014 is the difference of the two medians, and the median of the paired
differences is -0.044 (3/30 improve, p=5.6e-5). The THRESHOLD is unambiguous -- |d| <= 0.05 on the
paired statistic, which is what H2 below applies -- so the run continues under rule 7; what is
wrong is the anchor's label, and `asym_b` lands inside 0.05 either way. Both numbers are printed
so no reader has to guess which one a cell is comparable to.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from fps_grid import by_seq, jsons, load, paired  # noqa: E402
from wingrid import holm  # noqa: E402

ARMS = ["asym_s", "asym_t", "cv_nano", "cv_vit"]
REF = "asym_b"
# nota 28's paced curve, fitted on SAM2 arms at rates 0.023-0.046
FIT_A, FIT_B = 0.101, 0.433


def frozen(dirs: list[str], arm: str) -> list[str]:
    """Clips where every answer carried the same box. Pre-registered as INVALID, not as a 0: an
    arm that never moves is not scoring badly, it is not tracking. The assertion lives here and
    not in anyone's reading of the table."""
    bad = []
    for p in jsons(dirs, f"{arm}__*.json"):
        boxes = [tuple(r["box"]) for r in json.loads(p.read_text())["rows"] if r.get("box")]
        if len(boxes) > 5 and len(set(boxes)) == 1:
            bad.append(p.stem.split("__")[1])
    return bad


def rate(rows: dict, arm: str) -> float:
    v = [r["proc"] / r["frames"] for r in by_seq(rows, arm).values()]
    return float(np.median(v)) if v else float("nan")


def level(rows: dict, arm: str) -> tuple[float, int]:
    v = [r["mean_iou"] for r in by_seq(rows, arm).values()]
    return (float(np.median(v)), len(v)) if v else (float("nan"), 0)


def verdict_h1(m: float, w: int, n: int, p_holm: float) -> str:
    if abs(m) <= 0.05:
        return "estrecha"
    if abs(m) > 0.10 and w in (0, n) or (abs(m) > 0.10 and max(w, n - w) >= 20 and p_holm < 0.05):
        return "FALSADA"
    return "intermedia"


def h1(zoh: dict) -> None:
    print("H1  X - asym_b, familia Holm de 8. estrecha |d|<=0.05 / intermedia / FALSADA >0.10")
    cells, res = [], []
    for f in (0.0, 30.0):
        if f not in zoh:
            continue
        for a in ARMS:
            cells.append((a, f))
            res.append(paired(by_seq(zoh[f], a), by_seq(zoh[f], REF)))
    if not res:
        return print("    (faltan directorios)")
    adj = holm([r[3] for r in res])
    print(f"    {'brazo':10s}{'pausa':>7s}{'n':>4s}{'d mediana':>12s}{'gana':>9s}"
          f"{'p':>10s}{'p Holm':>10s}{'veredicto':>13s}")
    for (a, f), (n, m, w, p), q in zip(cells, res, adj):
        print(f"    {a:10s}{('sin' if not f else '30 ZOH'):>7s}{n:4d}{m:+12.3f}{w:5d}/{n:<3d}"
              f"{p:10.1e}{q:10.1e}{verdict_h1(m, w, n, q):>13s}")


def h2(zoh: dict) -> None:
    """Paced minus unpaced, per arm. Not a difference of medians: paired by clip, same as H1."""
    print("\nH2  pausado 30 ZOH - sin pausar, familia Holm propia de 4. no-op si |d|<=0.05")
    if not {0.0, 30.0} <= set(zoh):
        return print("    (faltan directorios)")
    res = [paired(by_seq(zoh[30.0], a), by_seq(zoh[0.0], a)) for a in ARMS + [REF]]
    adj = holm([r[3] for r in res[:4]]) + [float("nan")]  # asym_b is the anchor, not a test
    print(f"    {'brazo':10s}{'n':>4s}{'d mediana':>12s}{'gana':>9s}{'p':>10s}{'p Holm':>10s}"
          f"{'tasa 30':>9s}{'':>10s}")
    for a, (n, m, w, p), q in zip(ARMS + [REF], res, adj):
        tag = "  no-op" if abs(m) <= 0.05 else "  NO no-op"
        print(f"    {a:10s}{n:4d}{m:+12.3f}{w:5d}/{n:<3d}{p:10.1e}{q:10.1e}"
              f"{rate(zoh[30.0], a):9.2f}{tag + (' (ancla)' if a == REF else ''):>10s}")


def h3(zoh: dict) -> None:
    """The note-28 curve predicted where it has never had a point."""
    print("\nH3  curva de la nota 28 fuera de muestra a 120 fps: mIoU = "
          f"{FIT_A:+.3f}*log(tasa) {FIT_B:+.3f}")
    if 120.0 not in zoh:
        return print("    (falta el directorio de 120)")
    print(f"    {'brazo':10s}{'tasa':>7s}{'predicho':>10s}{'medido':>9s}{'error':>8s}"
          f"{'n':>4s}{'':>10s}")
    for a in ARMS + [REF]:
        r = rate(zoh[120.0], a)
        m, n = level(zoh[120.0], a)
        if not np.isfinite(r) or not n:
            continue
        pred = FIT_A * np.log(r) + FIT_B
        e = m - pred
        print(f"    {a:10s}{r:7.2f}{pred:10.3f}{m:9.3f}{e:+8.3f}{n:4d}"
              f"{('  dentro de 0.05' if abs(e) <= 0.05 else '  fuera'):>10s}")


def h4(zoh: dict, dirs: dict, keep: set) -> None:
    """Does the arm have a loss channel, and does it point at anything?

    Two numbers, because a channel that never fires and a channel that fires at random both look
    like "has one" in a lost% column: coverage is the share of GT-gap frames the arm answered
    None on, false alarm the share of Nones that landed where the target WAS.
    """
    print("\nH4  canal de perdida (descriptiva, sin umbral pre-registrado)")
    print(f"    {'brazo':10s}{'pausa':>7s}{'None%':>8s}{'clips con hueco':>17s}"
          f"{'cobertura hueco':>17s}{'falsa alarma':>14s}")
    for f in sorted(zoh):
        for a in ARMS + [REF]:
            tot = none = gap = gap_none = 0
            for p in jsons(dirs[f], f"{a}__*.json"):
                res = json.loads(p.read_text())
                if res["meta"]["seq"] not in keep:
                    continue  # `asym-repro` carries all 123 UAV123 clips; H1/H2 pair on 30
                gt = data.boxes(res["meta"]["seq"])
                rows = {r["i"]: r for r in res["rows"]}
                for i, g in enumerate(gt):
                    if i not in rows:
                        continue  # dropped by pacing, not an answer of None
                    tot += 1
                    isnone = rows[i].get("box") is None
                    none += isnone
                    if g is None:
                        gap += 1
                        gap_none += isnone
            if not tot:
                continue
            seqs = [json.loads(p.read_text())["meta"]["seq"] for p in jsons(dirs[f], f"{a}__*.json")]
            clips = sum(1 for s in seqs if s in keep and any(g is None for g in data.boxes(s)))
            cov = gap_none / gap if gap else float("nan")
            fa = (none - gap_none) / none if none else float("nan")
            print(f"    {a:10s}{('sin' if not f else f'{f:g}'):>7s}{100*none/tot:7.2f}%{clips:17d}"
                  f"{cov:17.3f}{fa:14.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--self-check", action="store_true",
                    help="re-derive the pre-registration's anchors from the control dirs alone")
    args = ap.parse_args()

    runs: dict[float, list[str]] = {}
    for d in args.dirs:
        f = json.loads(jsons([d])[0].read_text())["meta"].get("fps_stream") or 0.0
        runs.setdefault(f, []).append(d)
    zoh = {f: load(runs[f], False) for f in sorted(runs)}

    if args.self_check:
        u, p = by_seq(zoh[0.0], REF), by_seq(zoh[30.0], REF)
        common = sorted(set(u) & set(p))
        assert len(common) == 30, len(common)
        mu = float(np.median([u[s]["mean_iou"] for s in common]))
        mp = float(np.median([p[s]["mean_iou"] for s in common]))
        d = paired(p, u)
        assert abs(mu - 0.687) < 0.005 and abs(mp - 0.673) < 0.005, (mu, mp)
        assert abs(mp - mu + 0.014) < 0.005, (mp - mu)   # the pre-registration's -0.014
        assert abs(d[1] + 0.044) < 0.005, d              # the statistic H2 actually tests
        print(f"self-check ok: asym_b medianas {mu:.3f} sin pausar / {mp:.3f} pausada "
              f"(diferencia de medianas {mp - mu:+.3f}, la del pre-registro), "
              f"mediana de diferencias pareadas {d[1]:+.3f} en {d[2]}/{d[0]}")
        return

    print("H0  control: clips donde el brazo devolvio SIEMPRE la misma caja (INVALIDOS)")
    bad = {a: frozen([d for v in runs.values() for d in v], a) for a in ARMS}
    for a, v in bad.items():
        print(f"    {a:10s}{'ninguno' if not v else ', '.join(v)}")
    print()
    h1(zoh)
    h2(zoh)
    h3(zoh)
    # The 30 clips H1 pairs on, taken from the new run and not hardcoded: `asym-repro` carries all
    # 123 and counting a channel over a different population than the contrast is how two earlier
    # estimates in this campaign went wrong.
    h4(zoh, runs, set(by_seq(zoh[0.0], ARMS[0])))


if __name__ == "__main__":
    main()
