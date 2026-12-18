"""Plot the six late replies from the archived installed Linux game."""

import json
from pathlib import Path
import matplotlib.pyplot as plt
from verify import old_games

HERE = Path(__file__).resolve().parent


def draw():
    f = json.loads((HERE / "foundation.json").read_bytes())
    late = old_games(f)["linux"]["gaps"]
    assert all(row["wall_limit_ms_range"] == [150, 150] for row in late)
    x = list(range(len(late)))
    agent = [r["agent_wall_ms"] for r in late]
    elapsed = [r["wall_latency_s"] * 1000 for r in late]
    fig, ax = plt.subplots(figsize=(8, 4.2), layout="constrained")
    ax.barh(x, agent, color="#175b62", label="Inside the agent")
    ax.barh(
        x,
        [end - start for start, end in zip(agent, elapsed)],
        left=agent,
        color="#9fcac2",
        label="Rest of the reply time",
    )
    ax.axvline(
        150,
        color="#a3481c",
        linestyle="--",
        linewidth=2,
        label="150 ms limit on these six turns",
    )
    ax.set_yticks(x, labels=[str(r["issued_frame"]) for r in late])
    for i, (time, r) in enumerate(zip(elapsed, late)):
        count = len(r["missing_frames"])
        ax.text(
            time + 8, i, f"{time:.0f} ms  ·  {count} missed", va="center", fontsize=9
        )
    ax.set_xlim(0, max(elapsed) + 160)
    ax.invert_yaxis()
    ax.set_title(
        "Six replies accounted for eight missed maze turns",
        loc="left",
        fontweight="bold",
    )
    ax.set_xlabel("Milliseconds from handing over the picture to receiving the action")
    ax.set_ylabel("Picture frame")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(HERE / "late-replies.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    draw()
