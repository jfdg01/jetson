#!/usr/bin/env python3
"""Does any signal the tracker already writes see identity, or only conf's blindness?

    analysis/id_channels.py --eval raw/tlp-presence27 --fit raw/asym-lt --self-check

Pre-registered in notes/PREREG-alguna-senal-ve-la-identidad.md. Note 38 measured auc_id(conf) =
0.549 -- the peak channel cannot tell a box on the target from a box on something else. This asks
the same of the two other signals already in the JSON: the frame-0 cosine, and how much the box has
deformed against its own recent history.

Zero device time: reads JSON and ground truth that are already committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from on_target import ON, iou  # noqa: E402
from presence import roc_auc  # noqa: E402
from presence_band import gt_of, jsons  # noqa: E402
from wingrid import holm  # noqa: E402

ARM = "asym_b"
WIN = 30
MIN = 5


def deform(boxes: list) -> np.ndarray:
    """|log(area / median of the previous WIN areas)|, on the raw frame index. NaN before WIN
    boxes exist. Absolute value because bloating and shrinking are both anomalous -- the channel
    is "how much has this box deformed", not "has it grown"."""
    a = np.array([((b[2] - b[0]) * (b[3] - b[1])) if b is not None else np.nan for b in boxes])
    out = np.full(len(a), np.nan)
    for i in range(WIN, len(a)):
        prev = a[i - WIN:i]
        prev = prev[np.isfinite(prev) & (prev > 0)]
        if len(prev) and np.isfinite(a[i]) and a[i] > 0:
            out[i] = abs(np.log(a[i] / np.median(prev)))
    return out


def sequence(p: Path):
    """Present frames with a finite-conf box: conf, conf_cos, deformation, on-target, index."""
    arm, seq, gt = gt_of(p)
    if arm != ARM:
        return None
    rows = {r["i"]: r for r in json.loads(p.read_text())["rows"]}
    n = len(gt)
    dfm = deform([rows.get(i, {}).get("box") for i in range(n)])
    conf, cos, df, on, idx = [], [], [], [], []
    for i, g in enumerate(gt):
        r = rows.get(i)
        if g is None or r is None or r.get("box") is None:
            continue
        c, cc = r.get("conf"), r.get("conf_cos")
        if c is None or not np.isfinite(c):
            continue
        conf.append(float(c))
        cos.append(float(cc) if cc is not None else np.nan)
        df.append(dfm[i])
        on.append(iou(r["box"], g) >= ON)
        idx.append(i)
    if not conf:
        return None
    return seq, tuple(np.array(x) for x in (conf, cos, df, on, idx))


def load(dirs: list[str]) -> dict:
    out = {}
    for p in jsons(dirs):
        s = sequence(p)
        if s:
            out[s[0]] = s[1]
    return out


def auc_id(on: np.ndarray, v: np.ndarray, invert: bool = False) -> float:
    """AUC of the channel separating on-target from off-target. `invert` for deformation, where
    the anomalous class is the HIGH one, so the channel predicts off-target."""
    ok = np.isfinite(v)
    o, x = on[ok], (-v[ok] if invert else v[ok])
    if o.sum() < MIN or (~o).sum() < MIN:
        return float("nan")
    return float(roc_auc(o, x))


def per_sequence(seqs: dict) -> dict:
    return {seq: {"conf": auc_id(on, conf), "cos": auc_id(on, cos),
                  "deform": auc_id(on, df, invert=True)}
            for seq, (conf, cos, df, on, _) in seqs.items()}


def self_check(ev: dict, fit: dict, per: dict) -> None:
    assert len(ev) == 27, len(ev)
    assert len(fit) == 33, len(fit)
    m = float(np.nanmedian([v["conf"] for v in per.values()]))
    assert abs(m - 0.549) < 5e-4, f"auc_id(conf) mediano {m:.3f}, la nota 38 decia 0.549"
    assert np.nanmax(np.abs(deform([[0, 0, 10, 10]] * 40))) == 0.0
    assert roc_auc(np.array([0, 0, 1, 1], bool), np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert roc_auc(np.array([0, 0, 1, 1], bool), np.array([0.5] * 4)) == 0.5
    print(f"self-check ok: n = 27 y 33, auc_id(conf) mediano {m:.3f} como en la nota 38, "
          "deformacion 0.0 para area constante, AUC sintetico 1.0 y 0.5.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args()

    fit, ev = load([a.fit]), load([a.eval])
    per_ev, per_fit = per_sequence(ev), per_sequence(fit)
    if a.self_check:
        self_check(ev, fit, per_ev)

    print(f"\nauc_id: separa, dentro de los fotogramas PRESENTES, caja en objetivo (iou_gt >= {ON}) "
          f"de caja fuera. 0.5 = el canal no ve nada. Medianas por secuencia.")
    print(f"\n    {'conjunto':18s} {'n':>4s} {'conf':>7s} {'conf_cos':>9s} {'deformacion':>12s}")
    for label, per in ((Path(a.eval).name, per_ev), (Path(a.fit).name, per_fit)):
        n = sum(1 for v in per.values() if np.isfinite(v["conf"]))
        print(f"    {label:18s} {n:4d} "
              + " ".join(f"{np.nanmedian([v[k] for v in per.values()]):>{w}.3f}"
                         for k, w in (("conf", 7), ("cos", 9), ("deform", 12))))

    from scipy.stats import wilcoxon
    pairs, ps = [], []
    for k in ("cos", "deform"):
        d = np.array([v[k] - v["conf"] for v in per_ev.values()
                      if np.isfinite(v[k]) and np.isfinite(v["conf"])])
        pairs.append(d)
        ps.append(float(wilcoxon(d).pvalue) if len(d) and np.any(d) else 1.0)
    qs = holm(ps)

    print("\nFamilia Holm de 2 (U1, U2), solo sobre TLP")
    for i, (k, name, hi) in enumerate((("cos", "auc_id(conf_cos) - auc_id(conf)",
                                        "el coseno ve algo de identidad"),
                                       ("deform", "auc_id(deform)   - auc_id(conf)",
                                        "la geometria ve algo de identidad"))):
        d, p, q = pairs[i], ps[i], qs[i]
        m, wins = float(np.median(d)), int((d > 0).sum())
        v = (hi if m >= 0.05 and wins >= 19 and q < 0.05 else
             ("el coseno tampoco la ve" if k == "cos" else "la geometria tampoco la ve")
             if abs(m) < 0.02 else "intermedio")
        print(f"    U{i + 1}  {name}  n {len(d):3d}  gana {wins:3d}/{len(d):<3d}  "
              f"mediana {m:+.3f}  p {p:.1e}  p Holm {q:.1e}  {v}")
    short = sorted(s for s, v in per_ev.items()
                   if not (np.isfinite(v["conf"]) and np.isfinite(v["cos"])
                           and np.isfinite(v["deform"])))
    if short:
        print(f"    sin las tres celdas (menos de {MIN} en alguna clase): {', '.join(short)}")

    best = max(("conf", "cos", "deform"),
               key=lambda k: np.nanmedian([v[k] for v in per_ev.values()]))
    seq = max((v[best], s) for s, v in per_ev.items() if np.isfinite(v[best]))[1]
    conf, cos, df, on, idx = ev[seq]
    chan = {"conf": conf, "cos": cos, "deform": df}[best]
    sign = -1.0 if best == "deform" else 1.0
    print(f"\nPara la verificacion visual del §6: mejor canal = {best}, "
          f"su secuencia mas alta = {seq} ({per_ev[seq][best]:.3f})")
    for tag, mask, pick in (("fuera de objetivo, valor mas de en-objetivo", ~on, -sign),
                            ("en objetivo, valor mas extremo", on, sign)):
        m = mask & np.isfinite(chan)
        k = int(np.argmax(np.where(m, pick * chan, -np.inf)))
        print(f"    {tag}: fotograma {int(idx[k])}, {best} {chan[k]:.3f}, "
              f"conf {conf[k]:.3f}, en objetivo {bool(on[k])}")


if __name__ == "__main__":
    main()
