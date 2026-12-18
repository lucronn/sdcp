"""Plot the current live CPU readings against each complete request and reply."""
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from check import measure, read

HERE = Path(__file__).resolve().parent


def draw():
    regions = [("Board normalization", "#216482"), ("JPEG decode", "#ebad56"),
               ("Tile classes", "#4a987f"), ("HUD", "#aa7eaa"), ("Other CPU", "#9da8ad")]
    fig, axes = plt.subplots(2, 1, figsize=(9.2, 5.8), sharex=True)
    any_missing = False
    for ax, host, label in zip(axes, ("mac", "linux"), ("Mac", "Linux VM"), strict=True):
        run = read(HERE / (host + "-circuit.json.gz"))["games"]["blarglike"]
        raw = [json.loads(s) for s in gzip.decompress((HERE / (host + "-stages.jsonl.gz")).read_bytes()).splitlines()]
        rows = [measure(r, t) for r, t in zip(raw, run["turns"], strict=True)]
        times = [r["frame"] / 20 for r in rows]
        bottom = [0.] * len(rows)
        for i, name in enumerate(("normalize", "decode", "read_tiles", "read_hud", "other")):
            values = [(r["end"][1] / 1e6 - b if name == "other" else r["inclusive"][name][1] / 1e6)
                      for r, b in zip(rows, bottom, strict=True)]
            ax.bar(times, values, width=.16, bottom=bottom, color=regions[i][1], linewidth=0)
            bottom = [v + b for v, b in zip(values, bottom, strict=True)]
        ax.scatter(times, [r["relay_ms"] for r in rows], s=4, c="#262b2d", zorder=4)
        for frame in run["missing"]:
            any_missing = True
            ax.axvline(frame / 20, color="#b12738", linewidth=1, linestyle="--")
        ax.set_title(label, loc="left", fontsize=11)
        ax.set_ylabel("Milliseconds")
        ax.spines[["right", "top"]].set_visible(False)
        ax.set_ylim(bottom=0)
    axes[-1].set_xlabel("Game time (seconds)")
    axes[-1].set_xlim(0, 30)
    fig.suptitle("Time spent on each maze decision", x=.08, ha="left", fontweight="bold")
    handles = [Patch(color=c, label=n) for n, c in regions]
    handles.append(plt.Line2D([], [], marker=".", linewidth=0, color="#262b2d", label="Whole exchange"))
    if any_missing:
        handles.append(plt.Line2D([], [], color="#b12738", linestyle="--", label="Missing picture"))
    fig.legend(handles=handles, ncol=4, loc="lower center", frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, .10, 1, .94))
    fig.savefig(HERE / "turns.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    draw()
