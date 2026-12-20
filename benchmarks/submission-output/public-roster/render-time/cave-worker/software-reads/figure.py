"""Draw virtual software reads and the stock organizer milestones from the host clock."""

import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent


def series(folder, mode):
    with gzip.open(folder / (mode + "-devices.jsonl.gz"), "rt") as stream:
        rows = [json.loads(line) for line in stream]
    first = next(i for i, row in enumerate(rows) if row["game_started"])
    last = next(
        (i for i, row in enumerate(rows) if row["evaluation_complete"]), len(rows) - 1
    )
    game = rows[first : last + 1]
    x = [(r["host_ns"] - game[0]["host_ns"]) / 60e9 for r in game]
    y = [
        (
            r["devices"]["software"]["rd_bytes"]
            - game[0]["devices"]["software"]["rd_bytes"]
        )
        / 2**30
        for r in game
    ]
    host = [
        (r["host_process_read_bytes"] - game[0]["host_process_read_bytes"]) / 2**30
        for r in game
    ]
    events = [
        i
        for i in range(1, len(game))
        if game[i]["relaunches"] > game[i - 1]["relaunches"]
    ]
    return x, y, host, events


def render(folder=HERE):
    verified = json.loads((folder / "results.json").read_text())
    fig, axes = plt.subplots(
        1, 2, figsize=(10.5, 5.15), layout="constrained", sharex=True, sharey=True
    )
    colors = {"direct": "#8d3e27", "cached": "#146b70"}
    names = {"direct": "Direct reads", "cached": "Host page cache"}
    for mode in ("direct", "cached"):
        x, virtual, host, events = series(folder, mode)
        game = verified[mode]["game"]
        m, s = divmod(game["seconds"], 60)
        label = f"{names[mode]} · game clock {int(m)}:{int(s):02d}"
        for ax, y in zip(axes, (virtual, host), strict=True):
            ax.plot(x, y, color=colors[mode], label=label, linewidth=2.2)
            if events:
                ax.scatter(
                    [x[i] for i in events],
                    [y[i] for i in events],
                    s=65,
                    marker="X",
                    color=colors[mode],
                    edgecolor="white",
                    zorder=3,
                )
    fig.suptitle(
        "Cavebots disk reads during a ten-minute attempt",
        fontsize=17,
        fontweight="bold",
    )
    for ax, title in zip(
        axes,
        ("Guest reads from the software disk", "Host storage reads charged to QEMU"),
        strict=True,
    ):
        ax.set_title(title, loc="left", fontsize=12, pad=10)
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_locator(MaxNLocator(6))
        ax.grid(axis="y", color="#cbd4d8", alpha=0.7)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Cumulative data read (GiB)")
    fig.supxlabel("Minutes since the host first saw the game start", fontsize=11)
    axes[0].legend(loc="upper left", frameon=False)
    if any(verified[m]["trace"]["relaunch_windows"] for m in names):
        axes[1].text(
            0.03,
            0.93,
            "×  browser relaunch reported",
            transform=axes[1].transAxes,
            ha="left",
            va="top",
            color="#425354",
        )
    fig.savefig(folder / "software-reads.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    render()
