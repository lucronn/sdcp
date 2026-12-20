"""Show the four original final game pictures from the ordinary Linux circuit."""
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
GAMES = {"off_line": "Off Line", "blarglike": "Blarglike",
         "cavebots": "Cavebots", "asteroid_capitalist": "Asteroid Capitalist"}


def draw():
    result = json.loads((HERE / "results.json").read_bytes())
    measured = result["hosts"]["linux"]["modes"]["ordinary"]["games"]
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6.9))
    fig.subplots_adjust(left=.04, right=.96, top=.89, bottom=.04, hspace=.22, wspace=.08)
    fig.suptitle("Four starter games on Linux", x=.04, ha="left", fontsize=18, weight="bold")
    with tarfile.open(HERE / "linux/ordinary.tar.xz") as z:
        for ax, (game, name) in zip(axes.flat, GAMES.items(), strict=True):
            prefix = f"games/{game}/"
            hud = json.load(z.extractfile(prefix + "last-hud.json"))
            jpeg = z.extractfile(prefix + "last-hud.jpg").read()
            row = next(r for r in map(json.loads, z.extractfile(prefix + "turns.jsonl")) if r["frame"] == hud["frame"])
            assert sha256(jpeg).hexdigest() == row["image_sha256"]
            outcome = measured[game]["outcome"]
            if game == "cavebots":
                label = f"{outcome['paid_buildings']} buildings purchased"
            elif game == "asteroid_capitalist":
                label = f"${outcome['last_dollars']:,}"
            else:
                label = f"{outcome['last_points']:,} points"
            with Image.open(BytesIO(jpeg)) as image:
                ax.imshow(image, interpolation="lanczos")
            ax.set_title(f"{name}  ·  {label}", loc="left", fontsize=12)
            ax.set_axis_off()
    fig.savefig(HERE / "four-games.png", dpi=145, bbox_inches="tight", pad_inches=.14, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
