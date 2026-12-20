"""Plot the seven measured pairs without hiding the slower Mac trial."""
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
report = json.loads((HERE / "measurements.json").read_bytes())
fig, axes = plt.subplots(1, 2, figsize=(8.7, 4.2), sharey=True, layout="constrained")
for axis, host, label in zip(axes, ("mac", "linux"), ("Mac", "Linux VM"), strict=True):
    records = json.loads(gzip.decompress((HERE / (host+"-pairs.json.gz")).read_bytes()))
    summary = report["hosts"][host]["cpu_ns"]
    for pair in records["pairs"]:
        values = [sum(pair["readings"][role]["cpu_ns"])/1e6 for role in ("parent", "candidate")]
        axis.plot((0, 1), values, lw=1.4, marker="o", ms=3.5, color="#397985", alpha=.65)
    axis.set_title(f"{label}   ·   {summary['median_paired_reduction_percent']:.0f}% less CPU",
                   fontsize=12, loc="left", weight="bold")
    axis.set_xticks((0, 1), ("Original reader", "Exact board filter"))
    axis.set_xlim(-.25, 1.25)
    axis.set_ylim(0, 1650)
    axis.set_yticks(range(0, 1601, 400))
    axis.grid(axis="y", color="#dae2e2")
    axis.spines[["left", "top", "right"]].set_visible(False)
    axis.tick_params(length=0, pad=6)
axes[0].set_ylabel("Player CPU for 128 decisions (ms)")
fig.suptitle("The same 128 maze moves, with less processing", fontsize=16, weight="bold")
fig.savefig(HERE / "callback-cpu.png", dpi=150)
