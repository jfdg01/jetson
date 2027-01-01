from __future__ import annotations

import argparse
import json
import statistics as st
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from grounding import contract
from grounding.data.refdrone import load_refdrone
from grounding.eval.backends import JetsonBackend

RAW = HERE / "raw"
REMOTE = "/home/jfdg/grounding"
PROMPT_JSON_1000 = (
    'Locate "{target}". Return the bounding box as JSON '
    '{{"bbox": [x1, y1, x2, y2]}} with integer coordinates normalized from 0 to 1000.'
)
MODELS = {
    "ajustado": {
        "gguf": "phase3-terse100eos-1024-q8_0.gguf",
        "mmproj": "mmproj-phase3-terse100eos-1024-f16.gguf",
        "prompt": contract.GROUNDING_PROMPT,
        "scale": 100,
    },
    "sin-ajustar": {
        "gguf": "qwen2-vl-2b-base-q8_0.gguf",
        "mmproj": "mmproj-qwen2-vl-2b-base-f16.gguf",
        "prompt": PROMPT_JSON_1000,
        "scale": 1000,
    },
}


def parse_box(text, scale):
    clean = "".join(c if c.isdigit() or c in ".-" else " " for c in text)
    values = []
    for word in clean.split():
        try:
            values.append(float(word))
        except ValueError:
            continue
    if len(values) != 4:
        return None
    return [v * 100 / scale for v in values]


def score(row):
    box = parse_box(row["raw"], MODELS[row["model"]]["scale"])
    return None if box is None else contract.iou(box, row["gt"])


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def measure(model, side, n):
    path = RAW / f"{model}-{side}{f'-n{n}' if n else ''}.jsonl"
    done = {r["idx"] for r in read_rows(path)}
    samples = load_refdrone("val", max_samples=n)
    spec = MODELS[model]
    contract.GROUNDING_PROMPT = spec["prompt"]
    stats_log = f"/tmp/vlm-{model}-{side}.tegrastats"
    watcher = subprocess.Popen(
        ["ssh", "-tt", "jetson", f"tegrastats --interval 1000 > {stats_log}"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    backend = JetsonBackend(f"{REMOTE}/{spec['gguf']}", f"{REMOTE}/{spec['mmproj']}",
                            max_side=side, startup_timeout_s=300)
    start = time.time()
    try:
        with path.open("a") as out:
            for idx, sample in enumerate(samples):
                if idx in done:
                    continue
                stats = {}
                raw = backend.generate_stats(sample.image_path, sample.caption, stats)
                row = {"model": model, "side": side, "idx": idx,
                       "image": Path(sample.image_path).stem, "caption": sample.caption,
                       "gt": sample.bbox, "raw": raw, **stats}
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
                if (idx + 1) % 50 == 0:
                    print(f"[{model} {side}] {idx + 1}/{len(samples)} {time.time() - start:.0f}s", flush=True)
    finally:
        backend.close()
        watcher.terminate()
        watcher.wait(timeout=10)
        subprocess.run(["scp", "-q", f"jetson:{stats_log}", str(path.with_suffix(".tegrastats"))])
    print("DONE", json.dumps(summary(path)), flush=True)


def summary(path):
    rows = read_rows(path)
    ious = [score(r) for r in rows]
    med = lambda key: st.median(r[key] for r in rows)
    return {
        "arm": path.stem, "n": len(rows),
        "parse_pct": round(100 * sum(i is not None for i in ious) / len(rows), 1),
        "iou25_pct": round(100 * sum((i or 0) >= 0.25 for i in ious) / len(rows), 1),
        "iou50_pct": round(100 * sum((i or 0) >= 0.5 for i in ious) / len(rows), 1),
        "mean_iou": round(sum(i or 0 for i in ious) / len(rows), 3),
        "prompt_tokens": med("prompt_n"), "prompt_ms": med("prompt_ms"),
        "answer_tokens": med("predicted_n"), "answer_ms": med("predicted_ms"),
        "wall_ms": med("wall_ms"),
    }


def selfcheck():
    assert parse_box("10 20 30 40", 100) == [10, 20, 30, 40]
    assert parse_box('{"bbox": [100, 200, 300, 400]}', 1000) == [10, 20, 30, 40]
    assert parse_box("10 20 30", 100) is None
    assert parse_box("-", 100) is None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arms", nargs="*")
    parser.add_argument("--n", type=int, default=0)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    selfcheck()
    if args.summary:
        for path in sorted(RAW.glob("*.jsonl")):
            print(json.dumps(summary(path)))
    for arm in args.arms:
        name, side = arm.split(":")
        measure(name, int(side), args.n)
