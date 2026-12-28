"""Plot the four-minute Blarglike comparison from two recorded practice folders."""

import argparse
from datetime import date
import json
from math import nan
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D

import audit


ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "demos/dashboard/fonts"
if not FONTS.is_dir():
    FONTS = ROOT / "site/fonts"
DISPLAY = FontProperties(fname=FONTS / "barlow-semibold.ttf")
BODY = FontProperties(fname=FONTS / "dm-sans.ttf")
INK, QUIET, GRID = "#15273c", "#485d72", "#dce3eb"
CONTROL, TRIAL, PICKUP = "#335d9e", "#007262", "#ac4c0d"


def load(folder):
    receipt = json.loads((folder / "practice.json").read_bytes())
    detail, = json.loads((folder / "gga_run_details.json").read_bytes())["per_game_results"]
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    audit.check_turns(rows)
    settings = audit.check_clock(receipt, detail, rows)
    attempts = audit.check_attempts(folder, receipt, rows)
    return settings, rows, attempts


def pickup_at_change(parent, trial):
    for index, (a, b) in enumerate(zip(parent, trial, strict=True)):
        if a["image_sha256"] != b["image_sha256"]:
            raise ValueError("The cameras diverged before the first changed move")
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            return audit.route(trial, index).get("pickup")
    return None


def panel(score, charge, rows, attempts, name, color, ceiling):
    # A missing HUD sample breaks the line, including between attempts.
    times = [row["seconds"] for row in rows]
    for ax, key in ((score, "score"), (charge, "battery")):
        values = [(row.get("hud") or {}).get(key, nan) for row in rows]
        ax.step(times, values, where="post", color=color, lw=1.9)
        ax.set_xlim(0, 240)
        ax.set_xticks(range(0, 241, 60))
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=GRID, linewidth=.8)
        ax.tick_params(length=0, pad=6, colors=QUIET)
        ax.spines[:].set_visible(False)
        for tick in ax.get_xticklabels() + ax.get_yticklabels():
            tick.set_fontproperties(BODY)
            tick.set_fontsize(11)

    score.set_ylim(0, ceiling)
    score.set_yticks(range(0, ceiling + 1, 100 if ceiling <= 600 else 200))
    charge.set_ylim(-2, 52)
    charge.set_yticks(range(0, 51, 10))
    charge.set_xlabel("Game time (s)", fontproperties=BODY, color=QUIET, fontsize=12, labelpad=5)
    score.set_title(name, loc="left", color=color, fontproperties=DISPLAY, fontsize=17, pad=13)
    best = max(attempt["peak"]["score"] for attempt in attempts)
    score.set_title(f"Best score   {best:,}", loc="right", color=INK, fontproperties=DISPLAY,
                    fontsize=16, pad=13)
    empty = []
    for index, attempt in enumerate(attempts):
        peak = attempt["peak"]
        point = peak["seconds"], peak["score"]
        score.plot(*point, "o", color=color, markersize=7, markeredgecolor="white", clip_on=False)
        label = "First attempt" if index == 0 else "Retry" if len(attempts) == 2 else f"Retry {index}"
        score.annotate(f"{label}   {peak['score']:,}", point, xytext=(0, 7), textcoords="offset points",
                       ha="right" if peak["seconds"] > 205 else "center",
                       color=color, fontproperties=DISPLAY, fontsize=13)
        if end := attempt["depletion"]:
            empty.append(f"{end['seconds']:.1f} s")
            charge.plot(end["seconds"], 0, "X", color=INK, markersize=9,
                        markeredgecolor="white", clip_on=False, zorder=4)
    if empty:
        charge.plot(0, -.49, "X", transform=charge.transAxes, color=INK, markersize=8, clip_on=False)
        charge.text(.04, -.49, "Charge depleted at " + " and ".join(empty), va="center",
                    transform=charge.transAxes, fontproperties=BODY, color=INK, fontsize=12)


def chart(day, parent, trial, pickup):
    fig = Figure(figsize=(12.4, 7.2), facecolor="white")
    axes = fig.subplots(2, 2, sharex=True, height_ratios=[1.15, 1])
    fig.subplots_adjust(left=.083, right=.96, top=.77, bottom=.18, wspace=.22, hspace=.23)
    fig.text(.04, .931, "Blarglike    /    Four minutes of local practice",
             color=INK, fontproperties=DISPLAY, fontsize=23)
    fig.text(.96, .934, date.fromisoformat(day).strftime("%d %b %Y layout"),
             ha="right", color=QUIET, fontproperties=BODY, fontsize=13)
    fig.add_artist(Line2D([.04, .96], [.895, .895], transform=fig.transFigure, color=GRID))
    highest = max(a["peak"]["score"] for _, attempts in (parent, trial) for a in attempts)
    ceiling = round(highest * 1.18)
    panel(*axes[:, 0], *parent, "Previous agent", CONTROL, ceiling)
    panel(*axes[:, 1], *trial, "Trial agent", TRIAL, ceiling)
    for ax, label in zip(axes[:, 0], ("Score", "Charge")):
        ax.set_ylabel(label, fontproperties=DISPLAY, color=INK, fontsize=14, labelpad=8)

    if pickup:
        before, after = pickup["before"], pickup["after"]
        charge = axes[1, 1]
        point = after["seconds"], after["battery"]
        charge.plot(*point, "D", color=PICKUP, markersize=8, markeredgecolor="white", zorder=4)
        label = f"Battery at {after['seconds']:.1f} s\nCharge {before['battery']} to {after['battery']}"
        charge.annotate(label, point, xytext=(-27, 7), textcoords="offset points",
                        arrowprops=dict(arrowstyle="-", color=PICKUP, lw=1.3, shrinkB=5),
                        ha="right", va="center", color=PICKUP, fontproperties=DISPLAY, fontsize=12)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("parent_run", "trial_run", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    settings, parent, previous = load(args.parent_run)
    other, trial, revised = load(args.trial_run)
    if settings != other:
        raise ValueError("The two games have different practice settings")
    pickup = pickup_at_change(parent, trial)
    fig = chart(settings["date"], (parent, previous), (trial, revised), pickup)
    fig.savefig(args.output, format="png", dpi=144)


if __name__ == "__main__":
    main()
