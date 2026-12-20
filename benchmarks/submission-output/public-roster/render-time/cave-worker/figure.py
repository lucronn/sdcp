"""Plot the solo guest's recorded memory and the organizer's reported relaunches."""

from bisect import bisect_left
import gzip
import json
from pathlib import Path
import tarfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent


def figure():
    with tarfile.open(HERE / "memory-long.tar.xz") as archive:
        data = gzip.decompress(archive.extractfile("./pressure.jsonl.gz").read())
    rows = [
        r
        for line in data.splitlines()
        if (r := json.loads(line))["game_started"] and not r["evaluation_complete"]
    ]
    origin = rows[0]["boot_ns"]
    times = [(r["boot_ns"] - origin) / 1e9 for r in rows]
    minutes = [t / 60 for t in times]

    def stalls(key):
        result = []
        for i, current in enumerate(times):
            start = bisect_left(times, current - 30)
            elapsed = (rows[i][key]["full"] - rows[start][key]["full"]) / 1e6
            result.append(elapsed if current >= 30 else float("nan"))
        return result

    fig, (memory, pressure) = plt.subplots(
        2, 1, sharex=True, figsize=(9.3, 5.9), gridspec_kw={"height_ratios": [1.2, 1]}
    )
    fig.subplots_adjust(left=0.16, right=0.97, bottom=0.13, top=0.80, hspace=0.20)
    fig.text(
        0.16,
        0.94,
        "Cavebots on a fresh 1.5 GiB worker",
        fontsize=18,
        weight="bold",
        color="#172b37",
    )
    fig.text(
        0.16,
        0.885,
        "Guest measurements while the stock organizer ran Cavebots as its first game.",
        fontsize=10,
        color="#394e5b",
    )
    memory.plot(
        minutes,
        [r["mem_kib"]["MemAvailable"] / 1024 for r in rows],
        color="#226e6c",
        linewidth=1.2,
    )
    pressure.plot(
        minutes, stalls("io_pressure_us"), color="#787f38", linewidth=1.35, label="I/O"
    )
    pressure.plot(
        minutes,
        stalls("memory_pressure_us"),
        color="#345b89",
        linewidth=1.35,
        label="Memory",
    )
    pressure.legend(loc="upper left", ncol=2, frameon=False, fontsize=9)
    memory.set_ylabel("Available memory\n(MiB)")
    memory.set_ylim(bottom=0)
    pressure.set_ylabel("Stall time (seconds)\nin preceding 30 seconds")
    pressure.set_ylim(0, 30.5)
    pressure.set_xlabel("Wall minutes since the organizer announced the game")
    pressure.set_xlim(0, minutes[-1])
    pressure.xaxis.set_major_locator(MaxNLocator(nbins=9, integer=True))
    for axis in (memory, pressure):
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", color="#dce3e7", linewidth=0.7)
        axis.tick_params(colors="#394e5b")
    for key, label, color, style in [
        ("logged_relaunches", "Browser relaunch reported", "#b55625", "--"),
        ("logged_replays", "Full-game retry reported", "#744879", ":"),
    ]:
        previous = 0
        labeled = False
        for i, row in enumerate(rows):
            if row[key] > previous:
                memory.axvline(
                    minutes[i],
                    color=color,
                    linestyle=style,
                    linewidth=1.1,
                    label=label if not labeled else None,
                )
                pressure.axvline(
                    minutes[i], color=color, linestyle=style, linewidth=1.1
                )
                labeled = True
            previous = row[key]
    handles, labels = memory.get_legend_handles_labels()
    if handles:
        fig.legend(
            handles,
            labels,
            loc="upper left",
            bbox_to_anchor=(0.149, 0.866),
            frameon=False,
            ncol=2,
            fontsize=9,
        )
    fig.savefig(HERE / "solo-pressure.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    figure()
