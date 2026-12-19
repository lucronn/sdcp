"""Draw the three original late replies and the first cash difference in the repeat."""

import argparse
from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
from check import contents, flight_pairs, historical


def render():
    data = historical()
    source = contents(HERE / "historical-clocks.tar.xz")
    fig, (chart, previous, candidate) = plt.subplots(
        1, 3, figsize=(11.4, 3.6), width_ratios=(3.35, 1, 1), layout="constrained"
    )
    fig.suptitle(
        "Where the three late replies spent their time",
        x=0.04,
        ha="left",
        fontsize=18,
        fontweight="bold",
    )
    events = [
        (group, gap)
        for group, pair in data.items()
        for gap in pair["games"]["trial"]["gaps"]
    ]
    stages = [
        ("prepare_ms", "Prepare request", "#b5b8ba"),
        ("ready_to_agent_ms", "Wait for player", "#087c80"),
        ("agent_ms", "Player callback", "#b36a30"),
        ("return_ms", "Return reply", "#525968"),
    ]
    for i, (group, event) in enumerate(events):
        left = 0
        for key, name, color in stages:
            width = event[key]
            chart.barh(
                i,
                width,
                left=left,
                height=0.53,
                color=color,
                label=name if i == 0 else None,
            )
            left += width
        chart.text(
            left + 5, i, f"{event['round_trip_ms']:.0f} ms", va="center", fontsize=9
        )
    chart.set_yticks(
        range(len(events)),
        [
            f"{'First run' if group == 'first' else 'Repeat'} · {event['after'] / 20:g} s"
            for group, event in events
        ],
    )
    chart.invert_yaxis()
    chart.set(xlim=(0, 485), xlabel="Milliseconds from request to reply")
    chart.spines[["top", "right", "left"]].set_visible(False)
    chart.tick_params(axis="y", length=0)
    chart.legend(
        frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(0, -0.23), fontsize=9
    )
    for role, axis, label in (
        ("control", previous, "Previous player"),
        ("trial", candidate, "Placement player"),
    ):
        with Image.open(
            BytesIO(source[f"repeat-{role}/first-different-cash.jpg"])
        ) as pic:
            w, h = pic.size
            box = tuple(round(p * w / 1600) for p in (572, 8, 735, 40))
            axis.imshow(pic.crop(box), interpolation="nearest")
        axis.set_title(label, fontsize=11)
        axis.set_xlabel("At 6.20 seconds", fontsize=9)
        axis.set_xticks([])
        axis.set_yticks([])
    fig.savefig(HERE / "late-replies.png", dpi=150)
    plt.close(fig)


def render_pairs():
    data = flight_pairs(supplement=True)["runs"]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.6), layout="constrained")
    fig.suptitle(
        "Giving the notebook one CPU increased its wait",
        x=0.035,
        ha="left",
        fontsize=17,
        fontweight="bold",
    )
    styles = [
        ("shared", "Share all four CPUs", "#00777b"),
        ("split", "One CPU for the notebook", "#a95a32"),
    ]
    for ax, field, title in zip(
        axes,
        ("ready_to_agent_p95_ms", "missing"),
        ("Wait before player entry, p95 (ms)", "Missed turns out of 149"),
        strict=True,
    ):
        for group, prefix in enumerate(("july23-confirm", "july24")):
            for k, (mode, label, color) in enumerate(styles):
                y = group + (-0.17 if k == 0 else 0.17)
                v = data[f"{prefix}-{mode}"][field]
                ax.barh(
                    y, v, height=0.30, color=color, label=label if group == 0 else None
                )
                ax.annotate(
                    f"{v:.1f}" if field == "ready_to_agent_p95_ms" else str(v),
                    (v, y),
                    xytext=(4, 0),
                    textcoords="offset points",
                    va="center",
                    fontsize=10,
                )
        ax.set_title(title, loc="left", fontsize=12)
        ax.set_yticks([0, 1], ["July 23 repeat", "July 24"])
        ax.invert_yaxis()
        ax.set_xlim(0, 112 if field == "ready_to_agent_p95_ms" else 6)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].legend(
        frameon=False, ncol=2, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.15)
    )
    fig.savefig(HERE / "cpu-comparison.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--pairs",
        action="store_true",
        help="Plot the matched runs with verified CPU masks.",
    )
    if cli.parse_args().pairs:
        render_pairs()
    else:
        render()
