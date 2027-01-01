import random
import statistics as st

import measure as m

PAIRS = [
    ("ajustado-1024", "sin-ajustar-1024"),
    ("ajustado-768", "sin-ajustar-768"),
    ("ajustado-1024", "ajustado-768"),
    ("sin-ajustar-1024", "sin-ajustar-768"),
]


def hits(arm):
    return {r["idx"]: (m.score(r) or 0) >= m.contract.IOU_GATE_THRESHOLD for r in m.read_rows(m.RAW / f"{arm}.jsonl")}


def compare(a, b):
    images = {}
    for r in m.read_rows(m.RAW / f"{a}.jsonl"):
        images.setdefault(r["image"], []).append(r["idx"])
    hits_a, hits_b = hits(a), hits(b)
    groups = [(sum(hits_a[i] - hits_b[i] for i in idx), len(idx)) for idx in images.values()]
    rng = random.Random(42)
    draws = []
    for _ in range(5000):
        sample = rng.choices(groups, k=len(groups))
        draws.append(100 * sum(d for d, _ in sample) / sum(n for _, n in sample))
    draws.sort()
    diff = 100 * sum(d for d, _ in groups) / len(hits_a)
    return f"{a} - {b}: {diff:+.1f} puntos, IC95 [{draws[125]:.1f}, {draws[4874]:.1f}]"


def board(arm):
    ram, power = [], []
    for line in (m.RAW / f"{arm}.tegrastats").read_text(errors="ignore").splitlines():
        words = line.split()
        if "RAM" in words and "VDD_IN" in words:
            ram.append(int(words[words.index("RAM") + 1].split("/")[0]))
            power.append(int(words[words.index("VDD_IN") + 1].split("mW")[0]))
    return {"ram_max_mb": max(ram), "vdd_in_median_w": round(st.median(power) / 1000, 2)}


if __name__ == "__main__":
    for path in sorted(m.RAW.glob("*.jsonl")):
        print({**m.summary(path), **board(path.stem)})
    for a, b in PAIRS:
        print(compare(a, b))
