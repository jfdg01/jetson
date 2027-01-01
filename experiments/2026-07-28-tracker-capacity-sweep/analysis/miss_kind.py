#!/usr/bin/env python3
"""Is the off-target box on the wrong object, or on the right one badly framed? And what does the
gate throw away?

    analysis/miss_kind.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Pre-registered in notes/PREREG-identidad-o-encuadre.md. Note 38 measured that 25.0% of TLP's hits
are off target but its two visual checks landed in different classes -- KinBall1 f2803 on another
player, Sam f2178 on the right dancer with a full-body box against a torso annotation. This puts a
number on the split, and audits the other half of the scorer (present frames the gate calls ABSENT).

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from on_target import ON, band, iou  # noqa: E402
from presence_band import gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
D_ENC = 0.5   # frozen: centre within half a ground-truth diagonal -> the right object, wrong framing
MIN = 5


def centre_dist(a, b) -> float:
    """||centre(a) - centre(b)|| over the diagonal of b, the ground-truth box."""
    dx = (a[0] + a[2] - b[0] - b[2]) / 2.0
    dy = (a[1] + a[3] - b[1] - b[3]) / 2.0
    diag = np.hypot(b[2] - b[0], b[3] - b[1])
    return float(np.hypot(dx, dy) / diag) if diag > 0 else float("nan")


def sequence(p: Path):
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    conf, io, d, sc, idx = [], [], [], [], []
    for i, g in enumerate(gt):
        r = rows.get(i)
        if g is None or r is None or r.get("box") is None:
            continue
        c = r.get("conf")
        if c is None or not np.isfinite(c):
            continue
        b = r["box"]
        area = (g[2] - g[0]) * (g[3] - g[1])
        conf.append(float(c))
        io.append(iou(b, g))
        d.append(centre_dist(b, g))
        sc.append(((b[2] - b[0]) * (b[3] - b[1]) / area) if area > 0 else float("nan"))
        idx.append(i)
    if not conf:
        return None
    return seq, tuple(np.array(x) for x in (conf, io, d, sc, idx))


def load(dirs: list[str]) -> dict:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = s[1]
    return out


def per_sequence(seqs: dict, lo: float, hi: float) -> dict:
    """ACIERTO-HOY = present frame with conf > tau_hi (the band decides it and calls it present).
    FALLO-HOY = present frame with conf < tau_lo: decided, called absent, counted as a miss today."""
    out = {}
    for seq, (conf, io, d, sc, _) in seqs.items():
        hit, miss, on = conf > hi, conf < lo, io >= ON
        off = hit & ~on                       # the 25% of note 38
        ident = off & (d > D_ENC)
        out[seq] = {
            "n_off": int(off.sum()),
            "identidad": float(ident[off].mean()) if off.any() else float("nan"),
            "n_fallo": int(miss.sum()),
            "en_objetivo_fallo": float(on[miss].mean()) if miss.any() else float("nan"),
        }
    return out


def self_check(ev: dict, fit: dict, lo: float, hi: float) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit) == 33, len(fit)
    assert abs(lo - 0.3964) < 5e-4 and abs(hi - 0.7302) < 5e-4, (lo, hi)
    assert centre_dist([0, 0, 30, 40], [0, 0, 30, 40]) == 0.0
    assert abs(centre_dist([50, 0, 80, 40], [0, 0, 30, 40]) - 1.0) < 1e-9
    for seqs, n_want, on_want in ((ev, 27594, 0.750), (fit, 3627, 0.895)):
        c = np.concatenate([v[0] for v in seqs.values()])
        i = np.concatenate([v[1] for v in seqs.values()])
        h = c > hi
        assert int(h.sum()) == n_want, int(h.sum())
        assert abs((i[h] >= ON).mean() - on_want) < 5e-4, (i[h] >= ON).mean()
    for seq, frame, want in (("Sam", 2178, "ENCUADRE"), ("KinBall1", 2803, "IDENTIDAD")):
        conf, io, d, _, idx = ev[seq]
        k = int(np.where(idx == frame)[0][0])
        got = "IDENTIDAD" if d[k] > D_ENC else "ENCUADRE"
        assert io[k] < ON and got == want, f"{seq} f{frame}: iou {io[k]:.3f} d {d[k]:.3f} -> {got}"
    print("self-check ok: n = 27 y 33, banda 0.3964/0.7302, los agregados de la nota 38 (27594 con "
          "0.750 y 3627 con 0.895), d sintetico 0.0 y 1.0, y las dos imagenes ya vistas caen en su "
          "clase: Sam f2178 ENCUADRE, KinBall1 f2803 IDENTIDAD.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    lo, hi = band([a.fit])
    fit, ev = load([a.fit]), load([a.eval])
    if a.self_check:
        self_check(ev, fit, lo, hi)

    print(f"\nBanda ajustada sobre {Path(a.fit).name}: tau_lo {lo:.4f} tau_hi {hi:.4f}")
    print(f"\nFotogramas presentes decididos. ACIERTO-HOY = conf > tau_hi, FALLO-HOY = conf < tau_lo. "
          f"Fuera de objetivo = iou_gt < {ON}; IDENTIDAD = centro a mas de {D_ENC} diagonales.")
    print(f"\n    {'conjunto':18s} {'fuera':>7s} {'IDENT':>7s} {'d IDENT':>9s} {'escala ENC':>11s} "
          f"{'FALLO-HOY':>10s} {'en objetivo':>12s}")
    for name, seqs in (("eval", ev), ("fit", fit)):
        conf = np.concatenate([v[0] for v in seqs.values()])
        io = np.concatenate([v[1] for v in seqs.values()])
        d = np.concatenate([v[2] for v in seqs.values()])
        sc = np.concatenate([v[3] for v in seqs.values()])
        off = (conf > hi) & (io < ON)
        ident, miss = off & (d > D_ENC), conf < lo
        label = Path(a.eval if name == "eval" else a.fit).name
        print(f"    {label:18s} {int(off.sum()):7d} {ident[off].mean():7.3f} "
              f"{np.nanmedian(d[ident]):9.3f} {np.nanmedian(sc[off & ~ident]):11.3f} "
              f"{int(miss.sum()):10d} {(io[miss] >= ON).mean():12.3f}")

    from scipy.stats import binomtest
    per = per_sequence(ev, lo, hi)
    cells, ps = [], []
    for key, n_key in (("identidad", "n_off"), ("en_objetivo_fallo", "n_fallo")):
        ok = {s: v for s, v in per.items() if v[n_key] >= MIN and np.isfinite(v[key])}
        wins = sum(1 for v in ok.values() if v[key] > 0.5)
        ps.append(float(binomtest(wins, len(ok), 0.5).pvalue) if ok else 1.0)
        cells.append((key, ok, wins))
    qs = holm(ps)

    def verdict(i: int, wins: int, n: int, q: float) -> str:
        high = ("el fuera-de-objetivo es deriva", "el marcador tambien castiga cajas buenas")[i]
        low = ("el fuera-de-objetivo es encuadre",
               "lo que la puerta descarta estaba mal de todos modos")[i]
        if wins >= 19 and q < 0.05:
            return high
        return low if wins <= 8 else "intermedio"

    print("\nFamilia Holm de 2 (W1, W2), solo sobre TLP")
    for i, ((key, ok, wins), p, q) in enumerate(zip(cells, ps, qs)):
        med = np.nanmedian([v[key] for v in ok.values()]) if ok else float("nan")
        print(f"    W{i + 1}  {key:18s} n {len(ok):3d}  {wins:3d}/{len(ok):<3d}  mediana {med:.3f}  "
              f"p {p:.1e}  p Holm {q:.1e}  {verdict(i, wins, len(ok), q)}")
        short = sorted(s for s, v in per.items() if s not in ok)
        if short:
            print(f"        fuera (menos de {MIN}): {', '.join(short)}")

    pf = per_sequence(fit, lo, hi)
    print("\nUAV123, mismas columnas y SIN p (descriptivo):")
    for i, (key, n_key) in enumerate((("identidad", "n_off"), ("en_objetivo_fallo", "n_fallo"))):
        ok = {s: v for s, v in pf.items() if v[n_key] >= MIN and np.isfinite(v[key])}
        wins = sum(1 for v in ok.values() if v[key] > 0.5)
        med = np.nanmedian([v[key] for v in ok.values()]) if ok else float("nan")
        print(f"    W{i + 1}  {key:18s} n {len(ok):3d}  {wins:3d}/{len(ok):<3d}  mediana {med:.3f}")

    print("\nPara la verificacion visual del §7 del pre-registro:")
    best_fallo, best_ident = None, None
    for seq, (conf, io, d, _, idx) in ev.items():
        m = (conf < lo) & (io >= ON)
        if m.any():
            k = int(np.argmax(np.where(m, io, -np.inf)))
            if best_fallo is None or io[k] > best_fallo[3]:
                best_fallo = (seq, int(idx[k]), float(conf[k]), float(io[k]))
        m = (conf > hi) & (io < ON) & (d > D_ENC) & ~((idx == 2803) & (seq == "KinBall1"))
        if m.any():
            k = int(np.argmax(np.where(m, conf, -np.inf)))
            if best_ident is None or conf[k] > best_ident[2]:
                best_ident = (seq, int(idx[k]), float(conf[k]), float(io[k]), float(d[k]))
    print(f"    FALLO-HOY en objetivo: " + ("no hay ninguno" if best_fallo is None else
          f"{best_fallo[0]}, fotograma {best_fallo[1]}, conf {best_fallo[2]:.3f}, "
          f"iou_gt {best_fallo[3]:.3f}"))
    print(f"    IDENTIDAD (sin KinBall1 f2803): " + ("no hay ninguno" if best_ident is None else
          f"{best_ident[0]}, fotograma {best_ident[1]}, conf {best_ident[2]:.3f}, "
          f"iou_gt {best_ident[3]:.3f}, d {best_ident[4]:.2f}"))


if __name__ == "__main__":
    main()
