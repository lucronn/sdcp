"""Plot the September score from every observed HUD and crop the original shared junction."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
COLORS = {"parent": "#72502b", "candidate": "#007c83"}
LABELS = {"parent": "Installed", "candidate": "Candidate"}


def show_junction(view, jpeg, cells, arrows):
    with Image.open(BytesIO(jpeg)) as original:
        width, height = original.size
        tile = min(width / 30, height / 22)
        left, top = (width - 30 * tile) / 2, (height - 20 * tile) / 2
        player = cells.index("@")
        cx, cy = left + (player % 30 + .5) * tile, top + (player // 30 + .5) * tile
        x0, y0 = round(cx - 4.5 * tile), round(cy - 3 * tile)
        crop = original.crop((x0, y0, round(cx + 4.5 * tile), round(cy + 3 * tile)))
        view.imshow(crop, interpolation="nearest")
    for key, color in arrows:
        dx, dy = {"ArrowUp": (0,-1), "ArrowDown": (0,1),
                  "ArrowLeft": (-1,0), "ArrowRight": (1,0)}[key]
        x, y = cx-x0, cy-y0
        view.annotate("", (x+dx*tile, y+dy*tile), (x+dx*tile*.30, y+dy*tile*.30),
                      arrowprops=dict(arrowstyle="simple", facecolor=color, linewidth=1,
                                      mutation_scale=13, edgecolor="white", shrinkA=0, shrinkB=0))
    view.set_axis_off()


def draw():
    label = "september-regression"
    result = json.loads((HERE / (label + ".json")).read_bytes())
    turn = result["comparison"]["first_changed_reply_on_shared_picture"]
    frame = turn["frame"]
    fig, (view, chart) = plt.subplots(1, 2, figsize=(10, 4.3), width_ratios=(.9, 1.5))
    fig.subplots_adjust(left=.055, right=.96, bottom=.26, top=.78, wspace=.26)
    for role in ("parent", "candidate"):
        with tarfile.open(HERE / f"{label}-{role}.tar.xz") as archive:
            rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
            time, high = [0], [0]
            for row in rows:
                score = (row.get("hud") or {}).get("score", 0)
                if score > high[-1]:
                    time.append(row["seconds"] / 60)
                    high.append(score)
            summary = result["selected" if role == "parent" else "candidate"]
            assert high[-1] == summary["peak"]["score"]
            chart.step([*time, 10], [*high, high[-1]], where="post", color=COLORS[role],
                       linestyle="--" if role == "parent" else "-", label=LABELS[role], linewidth=2)
            if role == "candidate":
                jpeg = archive.extractfile(f"fork-{frame}.jpg").read()
                assert sha256(jpeg).hexdigest() == turn["jpeg_sha256"]
                current = next(r for r in rows if r["frame"] == frame)
    show_junction(view, jpeg, current["maze_tiles"], [(turn["parent_key"], COLORS["parent"]),
                                                     (turn["trial_key"], COLORS["candidate"])])
    view.set_title(f"Same screen at {frame/20:.1f} seconds", fontsize=11)
    chart.set(xlim=(0,10), ylim=(0, max(result["selected"]["peak"]["score"],result["candidate"]["peak"]["score"])*1.12),
              xlabel="Game minutes", ylabel="Best score so far")
    chart.set_xticks(range(0,11,2))
    chart.grid(axis="y", alpha=.18)
    chart.spines[["top","right"]].set_visible(False)
    chart.legend(loc="upper left", frameon=False)
    fig.suptitle("September 16 maze practice", x=.055, y=.95, ha="left", weight="bold", fontsize=18)
    a, b = result["selected"], result["candidate"]
    fig.text(.055,.095,f'First life: installed {a["first_life_peak"]["score"]:,}, candidate {b["first_life_peak"]["score"]:,}.',fontsize=11)
    fig.text(.055,.035,f'Ten-minute high: installed {a["peak"]["score"]:,}, candidate {b["peak"]["score"]:,}.',fontsize=11,weight="bold")
    fig.savefig(HERE / "september.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
