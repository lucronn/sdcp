"""Draw the two first-attempt score races from the original delivered game turns."""

import json
from pathlib import Path
import tarfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

HERE = Path(__file__).resolve().parent


def score_path(archive, evidence):
    with tarfile.open(archive) as tape:
        rows = [json.loads(line) for line in tape.extractfile("turns.jsonl")]
    times, best = [0], [0]
    for row in rows:
        score = (row.get("hud") or {}).get("score")
        if score is not None and score > best[-1]:
            times.append(row["seconds"] / 60)
            best.append(score)
    peak = evidence["peak"]
    assert (best[-1], times[-1]) == (peak["score"], peak["seconds"] / 60)
    assert len(rows) == evidence["turn_count"]
    times.append(evidence["game_seconds"] / 60)
    best.append(best[-1])
    return times, best


def render():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0), sharey=True, layout="constrained")
    highest = 0
    for axis, label, title in zip(
        axes, ("november", "june"), ("November 11", "June 15"), strict=True
    ):
        pair = json.loads((HERE / (label + ".json")).read_bytes())
        for role, file_tag, text, color, style in (
            ("selected", "selected", "Installed", "#27638a", "-"),
            ("candidate", "trial", "Candidate", "#ae4b1e", "--"),
        ):
            evidence = pair[role]
            times, scores = score_path(
                HERE / "mac" / f"{label}-{file_tag}.tar.xz", evidence
            )
            highest = max(highest, scores[-1])
            axis.step(
                times,
                scores,
                where="post",
                lw=2.2,
                color=color,
                ls=style,
                label=f"{text}  {scores[-1]:,}",
            )
            axis.scatter([times[-2]], [scores[-1]], color=color, s=24, zorder=3)
        axis.set_title(title, loc="left", fontsize=13)
        axis.set(xlim=(0, 10), xlabel="Game minutes")
        axis.set_xticks(range(0, 11, 2))
        axis.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=0.2)
        axis.legend(frameon=False, loc="upper left", fontsize=9)
    axes[0].set_ylabel("Highest pictured score so far")
    axes[0].set_ylim(0, highest * 1.04)
    fig.savefig(HERE / "score-races.png", dpi=160, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    render()
