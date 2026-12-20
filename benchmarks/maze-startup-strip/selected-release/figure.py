"""Draw the original July board beside the measured costs of reaching the first arrow."""
from io import BytesIO
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay import load_tape


def draw():
    games, images = load_tape()
    first = next(r for r in games["july"]["turns"] if r["params"].get("key") == "ArrowDown")
    shot = Image.open(BytesIO(images[first["image_sha256"]])).convert("RGB")
    entries = []
    for host, machine in (("mac", "Mac"), ("linux", "Linux VM")):
        boards = json.loads((HERE / f"{host}-live.json").read_bytes())["boards"]
        for name, board in boards.items():
            entries.append((machine + " · " + name.title(), board["parent"], board["candidate"]))

    fig = plt.figure(figsize=(10.6, 4.8), facecolor="#f8f8f4")
    fig.text(.045, .90, "CPU time to the first maze move", fontsize=22, weight="bold", color="#17212c")
    fig.text(.045, .83, "Previous and selected releases in 30-second organizer practice games", fontsize=11, color="#405365")
    left = fig.add_axes([.045, .235, .37, .52])
    left.imshow(shot)
    left.axis("off")
    fig.text(.045, .17, f"July board at game time {first['seconds']:.1f} s", fontsize=10, color="#405365")

    ax = fig.add_axes([.575, .235, .37, .48], facecolor=fig.get_facecolor())
    colors = ("#687687", "#007954")
    limit = max(v["through_first_arrow_cpu_ms"] for _, old, new in entries for v in (old, new))
    for y, (label, before, after) in enumerate(entries):
        xs = [v["through_first_arrow_cpu_ms"] for v in (before, after)]
        ax.plot(xs, [y, y], color="#b8c2c3", lw=3, zorder=2)
        for x, color in zip(xs, colors):
            ax.scatter(x, y, s=70, color=color, zorder=3)
            ax.annotate(f"{x:.0f}", (x, y), xytext=(0, 9), textcoords="offset points",
                        ha="center", color=color, weight="bold", fontsize=10)
    ax.set_yticks(range(len(entries)), [e[0] for e in entries], fontsize=10)
    ax.set_ylim(len(entries)-.55, -.65)
    ax.set_xlim(0, limit*1.13)
    ax.set_xlabel("Cumulative participant CPU (ms)", fontsize=10)
    ax.grid(axis="x", color="#dce0dc", linewidth=.7)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors="#405365")
    fig.legend([Line2D([], [], marker="o", linestyle="", color=c) for c in colors],
               ["Previous release", "Selected release"], loc="upper left", bbox_to_anchor=(.546, .815),
               frameon=False, ncol=2, fontsize=10, handletextpad=.2, columnspacing=1.1)
    fig.text(.045, .055, "One game per release on each board and host. Dots show measured callback CPU through the first arrow.",
             fontsize=9, color="#405365")
    fig.savefig(HERE / "opening-cost.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    draw()
