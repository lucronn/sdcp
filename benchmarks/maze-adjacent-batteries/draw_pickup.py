"""Show the same region of the original game pictures before and after the first changed arrow."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

from check import HERE, packed
from route_oracle import OFFSETS


def draw(result=None):
    if result is None:
        result = json.loads((HERE / "results.json").read_text())
    for month, pair in result["pairs"].items():
        frame = pair["comparison"]["first_matching_choice"]
        pickup = next((c for c in pair["trial"]["changes"] if c["frame"] == frame and c["arrival"]), None)
        if pickup:
            break
    else:
        raise ValueError("No matched first move and confirmed pickup suitable for the figure")
    ledger = {label: {r["frame"]: r for r in packed(HERE/(month+"-"+label+".json.gz"))["decisions"]}
              for label in ("selected", "trial")}
    before = ledger["trial"][frame]
    player = before["maze_tiles"].index("@")
    battery = player + OFFSETS[pickup["battery_move"]]
    arrival = pickup["arrival"]
    panels = [("Same starting picture", before), ("Selected agent", ledger["selected"][arrival]),
              ("Battery trial", ledger["trial"][arrival])]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6))
    for ax, (title, view) in zip(axes, panels, strict=True):
        path = HERE / "pictures" / (view["image_sha256"] + ".jpg")
        with Image.open(path) as image:
            w, h = image.size
            tile = min(w / 30, h / 22)
            x0, y0 = (w - tile*30)/2, (h - tile*20)/2
            bx, by = battery % 30, battery // 30
            cx, cy = (bx + player % 30 + 1) / 2, (by + player // 30 + 1) / 2
            rect = (round(x0 + (cx-3.3)*tile), round(y0 + (cy-2.4)*tile),
                    round(x0 + (cx+3.3)*tile), round(y0 + (cy+2.4)*tile))
            ax.imshow(image.crop(rect), interpolation="nearest")
            ax.add_patch(Rectangle((x0 + bx*tile - rect[0], y0 + by*tile - rect[1]),
                                   tile, tile, fill=False, edgecolor="#53d5f9", linewidth=2))
        ax.set_title(title, fontsize=12, loc="left")
        ax.set_xlabel(f'{view["seconds"]:.1f} s  ·  {view["hud"]["battery"]} charge')
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle(f'One battery on floor {pickup["floor"]}', x=.04, ha="left", fontweight="bold", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, .92))
    fig.savefig(HERE / "pickup.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    draw()
