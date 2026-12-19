"""Graph the number of occupied squares actually visible in each game picture."""

import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from audit import HERE, board, contents


def lengths(path, viewport):
    files = contents(path)
    timeline = {
        round(t * 20): k
        for p in json.loads(files["pictures.json"])
        for t, k in p["recent"]
    }
    cache = {}
    times, visible = [], []
    last = 0
    for tick, key in sorted(timeline.items()):
        if key not in cache:
            cache[key] = len(board(files["pictures/" + key + ".jpg"], viewport)[0])
        if tick > last + 1:
            times.append((last + 1) / 1200)
            visible.append(None)
        times.append(tick / 1200)
        visible.append(cache[key])
        last = tick
    return times, visible


def plot_recordings(settings, archives, labels, destination):
    figure, axes = plt.subplots(
        2, 1, figsize=(11.2, 6.8), sharex=True, constrained_layout=True
    )
    figure.suptitle(
        "How long the snake stayed alive", fontsize=20, x=0.06, ha="left", weight="bold"
    )
    for ax, (layout, caption) in zip(
        axes, (("wide", "Wide board"), ("fresh", "Fresh seed")), strict=True
    ):
        for role, color in zip(labels, ("#525c69", "#00807c"), strict=False):
            t, n = lengths(
                archives[role][layout],
                settings[layout]["viewport"],
            )
            ax.plot(t, n, color=color, linewidth=1.9, label=labels[role])
        ax.set_title(caption, loc="left", fontsize=13)
        ax.set_ylabel("Visible squares")
        ax.set_xlim(0, 10)
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", alpha=0.22)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, loc="upper left")
    axes[-1].set_xlabel("Game time (minutes)")
    axes[-1].set_xticks(range(11))
    figure.savefig(destination, dpi=130)
    plt.close(figure)


def plot(roles):
    settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]
    names = {"control": "Installed at start", "trial": "Trial player"}
    archives = {
        role: {k: HERE / f"{role}-{k}.tar.xz" for k in settings} for role in roles
    }
    plot_recordings(
        settings, archives, {r: names[r] for r in roles}, HERE / "length.png"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "roles", nargs="*", default=["control"], choices=("control", "trial")
    )
    plot(parser.parse_args().roles)
