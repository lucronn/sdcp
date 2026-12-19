"""Plot the row clears and show the final pictures from the ten-minute pair."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import contents


def render():
    result = json.loads((HERE / "result.json").read_bytes())
    rules = json.loads((HERE / "protocol.json").read_bytes())
    width, height = rules["settings"]["long"]["info"]["viewport"]
    x0, y0 = (width - 320) // 2, (height - 640) // 2
    fig = plt.figure(figsize=(12.6, 5.0), layout="constrained")
    layout = fig.add_gridspec(1, 3, width_ratios=(2.95, 1, 1), wspace=0.10)
    chart = fig.add_subplot(layout[0])
    fig.suptitle(
        "Ten minutes with falling blocks",
        x=0.04,
        ha="left",
        fontsize=20,
        fontweight="bold",
    )
    colors = {"control": "#806538", "trial": "#00777b"}
    for col, (role, label) in enumerate(
        (("control", "Previous player"), ("trial", "Placement trial")), 1
    ):
        sample = result["game"][role]
        marks = result["timeline"][role]["clears"]
        times = [0] + [m["seconds"] / 60 for m in marks] + [10]
        rows = [0] + [m["rows"] for m in marks] + [sample["rows_reconstructed"]]
        chart.step(
            times,
            rows,
            where="post",
            color=colors[role],
            label=f"{label} · {rows[-1]} rows",
            linewidth=2.4,
        )
        terminal = sample["terminal"]
        if terminal:
            when = terminal["frame"] / 1200
            chart.plot(when, rows[-1], marker="x", color=colors[role], markersize=9)
            chart.annotate(
                "Game over",
                (when, rows[-1]),
                xytext=(0, 9),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )
        data = contents(HERE / f"{role}-long.tar.xz")
        key = sample["last_picture"]
        jpeg = data["pictures/" + key + ".jpg"]
        assert sha256(jpeg).hexdigest() == key
        with Image.open(BytesIO(jpeg)) as im:
            photo = im.crop((x0, y0, x0 + 320, y0 + 640))
        ax = fig.add_subplot(layout[col])
        ax.imshow(photo, interpolation="nearest")
        ax.set_title(label, fontsize=12)
        ax.set_xlabel("Final picture", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    target = result["timeline"]["trial"]["time_to_twenty_s"]
    threshold = rules["min_rows_per_game"]
    chart.axhline(threshold, color="#5d6266", linestyle="--", linewidth=1)
    chart.annotate(
        f"Target · {threshold} rows",
        (9.9, threshold),
        xytext=(0, 4),
        textcoords="offset points",
        ha="right",
        fontsize=10,
    )
    if target is not None:
        chart.plot(target / 60, 20, "o", color=colors["trial"], markersize=5)
        chart.annotate(
            f"20 rows at {int(target) // 60}:{int(target) % 60:02d}",
            (target / 60, 20),
            xytext=(6, 6),
            textcoords="offset points",
            fontsize=10,
        )
    chart.set(
        xlim=(0, 10), xlabel="Minutes played", ylabel="Rows verified from the pictures"
    )
    chart.set_xticks(range(11))
    chart.set_ylim(
        -0.8,
        max(threshold, *(v["rows_reconstructed"] for v in result["game"].values()))
        + 2.2,
    )
    chart.yaxis.set_major_locator(MaxNLocator(integer=True))
    chart.grid(axis="y", color="#dddddd", linewidth=0.7)
    chart.spines[["top", "right"]].set_visible(False)
    chart.legend(frameon=False, loc="center right")
    fig.savefig(HERE / "ten-minutes.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    render()
