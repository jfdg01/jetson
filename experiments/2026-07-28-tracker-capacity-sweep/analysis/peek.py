#!/usr/bin/env python3
"""A labelled grid of chosen frames from one result JSON, for the mandatory visual check.

    analysis/peek.py raw/tlp-presence28/asym_b__ISS.json 160 200 450 700 --out /tmp/iss.png

Third time this got hand-rolled (notas 29 and 30 both drew it inline with cv2), so it lives here
now. GT in green, the arm's box in magenta, and a caption per cell carrying the frame index, whether
GT says PRESENTE or AUSENTE, and the arm's own conf/cos -- because the whole point of looking is to
catch conf disagreeing with the pixels, and that is unreadable if the numbers are in another file.

Refuses to write a grid it cannot caption: a cell with no frame on disk is a hard error, not a
black tile, since a black tile is exactly what a silent render failure looks like.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402

GT_C, ARM_C = (0, 220, 0), (220, 0, 220)


def cell(seq: str, i: int, gt, row: dict, w: int, h: int) -> np.ndarray:
    paths = data.frame_paths(seq)
    assert 0 <= i < len(paths), f"{seq}: frame {i} outside 0..{len(paths) - 1}"
    img = cv2.imread(str(paths[i]))
    assert img is not None, f"{seq}: cannot read {paths[i]}"
    if gt is not None:
        cv2.rectangle(img, (int(gt[0]), int(gt[1])), (int(gt[2]), int(gt[3])), GT_C, 3)
    b = row.get("box") if row else None
    if b:
        cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), ARM_C, 3)
    img = cv2.resize(img, (w, h - 34))
    bar = np.zeros((34, w, 3), np.uint8)
    c, k = (row or {}).get("conf"), (row or {}).get("conf_cos")
    txt = f"f{i}  {'PRESENTE' if gt is not None else 'AUSENTE'}  "
    txt += f"conf {c:.3f}" if c is not None else "conf -"
    if k is not None:
        txt += f"  cos {k:+.3f}"
    if not b:
        txt += "  sin caja"
    cv2.putText(bar, txt, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([img, bar])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("result_json")
    ap.add_argument("frames", type=int, nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1280, help="width of the whole grid")
    a = ap.parse_args()

    res = json.loads(Path(a.result_json).read_text())
    seq = res["meta"]["seq"]
    gt, rows = data.boxes(seq), {r["i"]: r for r in res["rows"]}
    cols = 2 if len(a.frames) > 2 else len(a.frames)
    cw = a.width // cols
    ch = int(cw * 9 / 16) + 34
    tiles = [cell(seq, i, gt[i], rows.get(i), cw, ch) for i in a.frames]
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    grid = np.vstack([np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)])

    # the assert the CLAUDE.md asks for: a grid that is one flat colour is a failed render, and it
    # exits 0 and logs like success unless something refuses it here.
    assert len(np.unique(grid.reshape(-1, 3), axis=0)) > 50, "grid is near-monochrome, render failed"
    cv2.imwrite(a.out, grid)
    print(f"{a.out}  {res['meta']['arm']} / {seq}  fotogramas {a.frames}  {grid.shape[1]}x{grid.shape[0]}")


if __name__ == "__main__":
    main()
