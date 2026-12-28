"""Plot the three recorded trail forks and the alternative keys on the same pictures."""

from argparse import ArgumentParser
import json
from pathlib import Path

from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle


FONTS = next(folder for root in Path(__file__).resolve().parents
             for folder in (root / "demos/dashboard/fonts", root / "site/fonts")
             if (folder / "barlow-semibold.ttf").is_file())
DISPLAY = FontProperties(fname=FONTS / "barlow-semibold.ttf")
BODY = FontProperties(fname=FONTS / "dm-sans.ttf")
INK, MUTED, EMPTY, EDGE = "#172b43", "#496075", "#edf1f5", "#c9d4de"
OLD, OLD_FILL = "#a94812", "#ffce91"
NEW, NEW_FILL = "#006858", "#93dacc"
FOOD = "#bc2363"
MOVES = {"ArrowUp": (0, -1), "ArrowDown": (0, 1), "ArrowLeft": (-1, 0), "ArrowRight": (1, 0)}
FORKS = (("wide", 10592, "Wide"), ("wide", 10624, "Wide"), ("holdout", 8652, "Tall"))
SIDE = 25


def step(cell, direction):
    dx, dy = MOVES[direction]
    return (cell[0] + dx) % SIDE, (cell[1] + dy) % SIDE


def region(start, direction, occupied, exit_data):
    first = step(start, direction)
    if first != tuple(exit_data["step"]) or first in occupied:
        raise ValueError(f"Invalid first step for {direction}")
    seen = {first}
    pending = [first]
    while pending:
        cell = pending.pop()
        for key in MOVES:
            neighbor = step(cell, key)
            if neighbor not in occupied and neighbor not in seen:
                seen.add(neighbor)
                pending.append(neighbor)
    if len(seen) != exit_data["space"]:
        raise ValueError(f"Reachable area disagrees with the recording for {direction}")
    return seen


def read_fork(parent, trial, game, frame):
    if parent["games"][game]["archive"] != trial["games"][game]["archive"]:
        raise ValueError("The players used different camera archives")
    old, new = [next(p for p in data["games"][game]["pivots"] if p["frame"] == frame)
                for data in (parent, trial)]
    if (old != dict(new, replay=old["replay"]) or old["recorded"] != old["replay"]
            or old["recorded"] != {"tool": "skip", "params": {}} or new["replay"]["tool"] != "press_key"
            or not old["wrap"] or old["measured_delay"] != 1):
        raise ValueError(f"Expected matching cameras, one committed step and a changed turn at {frame}")
    poses = {pose["frame"]: pose for pose in old["poses"]}
    view = poses[frame]
    cells = {tuple(cell) for cell in view["body"]}
    forward = old["heading"]
    turn = new["replay"]["params"]["key"]
    start = tuple(old["committed"])
    if (view["picture"] != old["picture"] or len(cells) != view["length"]
            or tuple(view["head"]) not in cells or start in cells or step(view["head"], forward) != start
            or start != tuple(poses[frame + 4]["head"])
            or step(start, forward) != tuple(poses[frame + 8]["head"])):
        raise ValueError(f"Unconfirmed control path at {frame}")
    occupied = cells | {start}
    before = region(start, forward, occupied, old["exits"][forward])
    after = region(start, turn, occupied, old["exits"][turn])
    if before & after:
        raise ValueError(f"Expected distinct exits at {frame}")
    return view, start, ((forward, before, OLD, OLD_FILL), (turn, after, NEW, NEW_FILL))


def panel(fig, left, width, label, view, start, choices):
    height = width * fig.get_figwidth() / fig.get_figheight()
    ax = fig.add_axes((left, .266, width, height))
    board = [[0] * SIDE for _ in range(SIDE)]
    for x, y in view["body"]:
        board[y][x] = 1
    for value, (_, cells, _, _) in enumerate(choices, start=2):
        for x, y in cells:
            board[y][x] = value
    ax.imshow(board, cmap=ListedColormap([EMPTY, INK, OLD_FILL, NEW_FILL]),
              vmin=0, vmax=3, interpolation="nearest", origin="upper")
    ticks = [i - .5 for i in range(SIDE + 1)]
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.tick_params(bottom=False, left=False, labelbottom=False, labelleft=False)
    ax.grid(color="white", alpha=.42, lw=.4)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(EDGE)
    ax.set_title(f"{label}   ·   Frame {view['frame']:,}", loc="left",
                 fontproperties=DISPLAY, color=INK, fontsize=15, pad=11)
    ax.set_title(f"Length {view['length']}", loc="right", fontproperties=BODY,
                 color=MUTED, fontsize=11, pad=11)
    ax.plot(*view["head"], "o", color="white", ms=5)
    ax.plot(*start, "s", mfc="white", mec=INK, mew=1.4, ms=8)
    if view["food"] is not None:
        ax.plot(*view["food"], "o", color=FOOD, mec="white", ms=8)

    for row, (key, cells, color, fill) in enumerate(choices):
        dx, dy = MOVES[key]
        x, y = step(start, key)
        ax.arrow(x - .4 * dx, y - .4 * dy, .85 * dx, .85 * dy,
                 width=.22, head_width=.82, head_length=.53, length_includes_head=True,
                 color=color, linewidth=0, zorder=4)
        y_line = .218 - .062 * row
        fig.add_artist(Rectangle((left, y_line - .013), .015, .026, transform=fig.transFigure,
                                 facecolor=fill, edgecolor=color, lw=.8))
        direction = key.removeprefix("Arrow").lower()
        action = f"Control skipped, moved {direction}" if row == 0 else f"Trial proposed turning {direction}"
        fig.text(left + .024, y_line, action, color=color, fontproperties=DISPLAY,
                 fontsize=13, va="center")
        fig.text(left + width, y_line, f"{len(cells)} cells", ha="right", va="center",
                 color=color, fontproperties=DISPLAY, fontsize=14)


def figure(parent, trial):
    fig = Figure(figsize=(13.2, 7.4), facecolor="white")
    fig.text(.035, .928, "Reachable space at three trail decisions",
             fontproperties=DISPLAY, fontsize=24, color=INK)
    fig.text(.035, .867, "The maps follow the original player. The trial chose a turn independently for each recorded position.",
             fontproperties=BODY, fontsize=12.5, color=MUTED)
    for i, (game, frame, label) in enumerate(FORKS):
        panel(fig, .035 + i * .318, .294, label, *read_fork(parent, trial, game, frame))
    fig.add_artist(Line2D([.035, .965], [.102, .102], transform=fig.transFigure, color=EDGE, lw=.9))
    markers = [
        Line2D([], [], marker="s", color=INK, label="Body", ms=10),
        Line2D([], [], marker="o", mfc="white", mec=INK, mew=2.4, label="Head", ms=8),
        Line2D([], [], marker="s", mfc="white", mec=INK, mew=1.4, label="Turn point one step ahead", ms=9),
        Line2D([], [], marker="o", color=FOOD, label="Food", ms=9),
        Line2D([], [], marker="s", color=EMPTY, mec=EDGE, label="Other open cells", ms=10),
    ]
    legend_font = BODY.copy()
    legend_font.set_size(11.5)
    fig.legend(handles=markers, loc="center left", bbox_to_anchor=(.035, .052), ncols=5,
               frameon=False, prop=legend_font, labelcolor=INK, handlelength=0, borderaxespad=0,
               columnspacing=2.2, handletextpad=1.1)
    fig.text(.965, .052, "Opposite edges connect", va="center", ha="right",
             fontproperties=BODY, fontsize=11, color=MUTED)
    return fig


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("parent", "trial", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    chart = figure(json.loads(args.parent.read_bytes()), json.loads(args.trial.read_bytes()))
    chart.savefig(args.output, dpi=150, format="png")
