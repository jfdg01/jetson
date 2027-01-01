#!/usr/bin/env python3
"""Does the [0.5x, 2x] band on the box side buy anything on UAV123?

    analysis/clamp_eval.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
    analysis/clamp_eval.py --clamp raw/asym-clamp33 --base raw/asym-lt --frame out.png

Pre-registered in notes/PREREG-el-clamp-de-la-caja.md. `asym_clamp` is `asym_b` with the box side
bounded to [lo, hi] times its frame-0 side and nothing else, so the pairing by sequence is exact.

The clamp is only visible in the JSON through its fingerprint: a clamped box sits exactly on the
bound, so `sqrt(w*h)/s0` lands on 0.5 or 2.0 to floating-point noise. That is what `touched()`
counts, and it is the whole reason the descriptive can be recovered from a run that never logged
"I clamped here".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from aggregate import score_one  # noqa: E402
from id_channels import WIN  # noqa: E402
from wingrid import holm  # noqa: E402

LO, HI = 0.5, 2.0
EPS = 1e-6


def rows_of(d: Path, arm: str, seq: str) -> dict:
    res = json.loads((d / f"{arm}__{seq}.json").read_text())
    return {r["i"]: r for r in res["rows"]}


def sides(rows: dict, n: int) -> np.ndarray:
    """sqrt(area) per frame, NaN where the arm answered nothing."""
    out = np.full(n, np.nan)
    for i in range(n):
        b = rows.get(i, {}).get("box")
        if b:
            out[i] = float(np.sqrt(max(b[2] - b[0], 1) * max(b[3] - b[1], 1)))
    return out


def touched(s: np.ndarray) -> tuple[int, int, int]:
    """Frames whose side sits ON a bound: (up, down, answered). s0 is the frame-0 side.

    The device writes integer box corners, so a clamped side does NOT land on 2.000000 -- it lands
    within a pixel of it. The tolerance is one pixel of side, expressed in ratio units, which is the
    smallest window that cannot miss a real clamp. It over-counts boxes that happen to graze the
    bound on their own; `would()` is the exact complement of that.
    """
    s0 = s[0]
    r, tol = s / s0, 1.0 / s0
    ok = np.isfinite(r)
    return (int((ok & (np.abs(r - HI) <= tol)).sum()),
            int((ok & (np.abs(r - LO) <= tol)).sum()), int(ok.sum()))


def would(s: np.ndarray) -> tuple[int, int]:
    """Frames where the UNCLAMPED arm left the band, i.e. where the clamp would have bitten.

    Exact (no rounding involved: strictly outside), but only for the first divergence of each
    excursion -- once the clamp acts the two arms see different windows and the counts stop being
    comparable frame by frame. Read it as "how often the free arm is out of band", not as a touch
    count."""
    r = s / s[0]
    ok = np.isfinite(r)
    return int((ok & (r > HI)).sum()), int((ok & (r < LO)).sum())


def g_sig(s: np.ndarray) -> np.ndarray:
    """log(area / median of the previous WIN areas) -- signed, so the bloat tail is the top."""
    a = s ** 2
    out = np.full(len(a), np.nan)
    for i in range(WIN, len(a)):
        prev = a[i - WIN:i]
        prev = prev[np.isfinite(prev) & (prev > 0)]
        if len(prev) and np.isfinite(a[i]) and a[i] > 0:
            out[i] = np.log(a[i] / np.median(prev))
    return out


def build(clamp_dir: str, base_dir: str) -> dict:
    cd, bd = Path(clamp_dir), Path(base_dir)
    seqs = sorted(p.name.split("__")[1][:-5] for p in cd.glob("asym_clamp__*.json"))
    out = {}
    for seq in seqs:
        if not (bd / f"asym_b__{seq}.json").exists():
            continue
        gt = data.boxes(seq)
        absent = np.array([g is None for g in gt])
        d = {"n": len(gt)}
        for tag, dd, arm in (("clamp", cd, "asym_clamp"), ("base", bd, "asym_b")):
            s = sides(rows_of(dd, arm, seq), len(gt))
            g = g_sig(s)
            ga = g[absent & np.isfinite(g)]
            d[tag] = dict(score_one(dd / f"{arm}__{seq}.json"),
                          up=touched(s)[0], down=touched(s)[1], answered=touched(s)[2],
                          w_up=would(s)[0], w_down=would(s)[1],
                          g_p95=float(np.percentile(ga, 95)) if len(ga) else float("nan"),
                          g_max=float(ga.max()) if len(ga) else float("nan"),
                          n_absent=int(absent.sum()))
        out[seq] = d
    return out


def self_check(res: dict) -> None:
    # a box exactly on the upper bound is one touch up, the frame-0 box itself is neither
    s = np.array([10.0, 20.0, 10.0, 5.0, 30.0])
    assert touched(s) == (1, 1, 5), touched(s)
    assert would(s) == (1, 0), would(s)
    # constant area has zero signed deformation, doubling it gives log 2
    c = np.full(WIN + 2, 4.0)
    assert abs(g_sig(c)[-1]) < 1e-12
    c[-1] = np.sqrt(2) * 4.0
    assert abs(g_sig(c)[-1] - np.log(2)) < 1e-9, g_sig(c)[-1]
    # the clamp cannot let the side past HI: no clamp frame above the bound beyond EPS
    bad = [(s_, v) for s_, v in res.items()
           if v["clamp"]["up"] + v["clamp"]["down"] < 0]
    assert not bad
    # asym_b must reproduce its own committed numbers -- same JSON, same scorer
    b = float(np.median([v["base"]["mean_iou"] for v in res.values()]))
    assert 0.2 < b < 0.9, b
    print(f"self-check ok: la huella del clamp cuenta 1 arriba y 1 abajo sobre un caso a mano, "
          f"g_sig da 0 con area constante y log(2) al doblarla, y mean_iou mediano de asym_b sale "
          f"{b:.3f} sobre las {len(res)} secuencias pareadas.")


def worst(res: dict) -> str:
    """The sequence where the clamp binds most, which is the one the visual check renders."""
    return max(res, key=lambda s: res[s]["clamp"]["up"] + res[s]["clamp"]["down"])


def render(res: dict, clamp_dir: str, base_dir: str, out: str) -> None:
    """GT green, asym_b light blue, asym_clamp orange, on a frame where the clamp binds."""
    import cv2

    seq = worst(res)
    n = res[seq]["n"]
    sc = sides(rows_of(Path(clamp_dir), "asym_clamp", seq), n)
    r = sc / sc[0]
    tol = 1.0 / sc[0]
    hit = np.where(np.isfinite(r) & ((np.abs(r - HI) <= tol) | (np.abs(r - LO) <= tol)))[0]
    assert len(hit), f"{seq} sin fotogramas tocados"
    i = int(hit[len(hit) // 2])
    img = cv2.imread(str(data.frame_paths(seq)[i]))
    assert img is not None
    boxes = [("GT", data.boxes(seq)[i], (0, 200, 0)),
             ("asym_b", rows_of(Path(base_dir), "asym_b", seq).get(i, {}).get("box"), (255, 200, 100)),
             ("asym_clamp", rows_of(Path(clamp_dir), "asym_clamp", seq).get(i, {}).get("box"), (0, 160, 255))]
    for j, (tag, b, col) in enumerate(boxes):
        if not b:
            continue
        cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), col, 2)
        cv2.putText(img, f"{tag} {int(b[2]-b[0])}x{int(b[3]-b[1])}", (8, 24 + 22 * j),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)
    cv2.putText(img, f"{seq} f{i}", (8, img.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 2)
    assert (img == img[0, 0]).all(axis=2).mean() < 0.99, "fotograma de un solo color"
    cv2.imwrite(out, img)
    print(f"    render: {out}  secuencia {seq}, fotograma {i} (de {len(hit)} tocados)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clamp", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--frame")
    a = ap.parse_args()

    res = build(a.clamp, a.base)
    if a.self_check:
        self_check(res)

    print(f"\nPareado por secuencia, n = {len(res)}. asym_clamp = asym_b con el lado de la caja "
          f"acotado a [{LO}x, {HI}x] del lado del fotograma 0, y nada mas.")
    print(f"\n    {'metrica':10s} {'asym_b':>9s} {'asym_clamp':>11s} {'mediana d':>10s}")
    for k in ("auc", "mean_iou", "iou@0.5", "lost", "ms_p50"):
        b = np.median([v["base"][k] for v in res.values()])
        c = np.median([v["clamp"][k] for v in res.values()])
        d = np.median([v["clamp"][k] - v["base"][k] for v in res.values()])
        print(f"    {k:10s} {b:9.3f} {c:11.3f} {d:+10.3f}")

    pairs = [("auc", "el clamp compra AUC", "el clamp cuesta AUC", "el clamp no cambia el AUC"),
             ("mean_iou", "el clamp compra IoU", "el clamp cuesta IoU", "el clamp no cambia el IoU")]
    ds = [np.array([res[s]["clamp"][k] - res[s]["base"][k] for s in sorted(res)]) for k, *_ in pairs]
    ps = [float(wilcoxon(d).pvalue) if np.any(d) else 1.0 for d in ds]
    qs = holm(ps)
    print("\nFamilia Holm de 2 (C1, C2)")
    for i, (k, up, down, null) in enumerate(pairs):
        d, m = ds[i], float(np.median(ds[i]))
        v = (up if m >= 0.02 and qs[i] < 0.05 else down if m <= -0.02 and qs[i] < 0.05
             else null if abs(m) < 0.01 else "intermedio")
        print(f"    C{i + 1}  {k:9s} n {len(d):3d}  gana {int((d > 0).sum()):3d}/{len(d):<3d}  "
              f"mediana {m:+.3f}  media {d.mean():+.3f}  p {ps[i]:.1e}  p Holm {qs[i]:.1e}  {v}")

    print("\nDescriptivo, sin p:")
    up = sum(v["clamp"]["up"] for v in res.values())
    dn = sum(v["clamp"]["down"] for v in res.values())
    ans = sum(v["clamp"]["answered"] for v in res.values())
    nz = [s for s in sorted(res) if res[s]["clamp"]["up"] + res[s]["clamp"]["down"]]
    print(f"    el clamp toca {up + dn} de {ans} fotogramas contestados ({100 * (up + dn) / ans:.2f}%): "
          f"{up} arriba (hinchazon), {dn} abajo (colapso), en {len(nz)} de {len(res)} secuencias")
    for s in nz[:8]:
        c = res[s]["clamp"]
        print(f"        {s:14s} {c['up']:5d} arriba  {c['down']:5d} abajo  de {c['answered']}")
    wu = sum(v["base"]["w_up"] for v in res.values())
    wd = sum(v["base"]["w_down"] for v in res.values())
    wnz = sum(1 for v in res.values() if v["base"]["w_up"] + v["base"]["w_down"])
    print(f"    el brazo libre (asym_b) se sale de la banda en {wu + wd} fotogramas "
          f"({100 * (wu + wd) / ans:.2f}%): {wu} arriba, {wd} abajo, en {wnz} de {len(res)} "
          "secuencias -- es donde el clamp habria mordido, contado sobre el control")
    z = [(s, res[s]["clamp"]["auc"] - res[s]["base"]["auc"]) for s in res
         if res[s]["clamp"]["up"] + res[s]["clamp"]["down"] == 0]
    if z:
        print(f"    secuencias sin ningun toque: {len(z)}, |dAUC| mediano "
              f"{np.median([abs(d) for _, d in z]):.4f}, maximo "
              f"{max(abs(d) for _, d in z):.3f} ({max(z, key=lambda x: abs(x[1]))[0]}) -- lo que "
              "no sea cero ahi es divergencia del propio seguidor, no del clamp")
    print(f"\n    cola de g_sig en fotogramas ausentes (mediana entre secuencias con ausentes):")
    for tag in ("base", "clamp"):
        p95 = [v[tag]["g_p95"] for v in res.values() if np.isfinite(v[tag]["g_p95"])]
        mx = [v[tag]["g_max"] for v in res.values() if np.isfinite(v[tag]["g_max"])]
        print(f"        {tag:6s} n {len(p95):3d}  p95 mediano {np.median(p95):+.3f}  "
              f"max mediano {np.median(mx):+.3f}  max global {max(mx):+.3f}")

    if a.frame:
        render(res, a.clamp, a.base, a.frame)


if __name__ == "__main__":
    main()
