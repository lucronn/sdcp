"""Enlarge the actual iron counter from the final picture of the Mac trial."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent


def draw(path):
    game = HERE / "games/mac-candidate"
    src = json.loads((game / "source.json").read_bytes())
    ep = json.loads((game / "practice.json").read_bytes())
    end = ep["cave_survival"]["best_battle_hud_interval"]["images"]["end"]
    picture = HERE / "pictures" / src["pictures"][end["image"]]
    assert sha256(picture.read_bytes()).hexdigest() == end["sha256"]
    with Image.open(picture) as raw:
        assert raw.size == (1600, 900)
        counter = raw.crop((553, 829, 805, 872))
    fig = plt.figure(figsize=(7.7, 3), facecolor="#f8f7f3")
    fig.text(
        0.055,
        0.83,
        "What did the iron counter say?",
        fontsize=20,
        weight="bold",
        color="#23302d",
    )
    panel = fig.add_axes([0.055, 0.27, 0.52, 0.39])
    panel.imshow(counter, interpolation="nearest")
    panel.set_axis_off()
    fig.text(
        0.055, 0.16, "Original game picture, 59.8 seconds", fontsize=10, color="#46534f"
    )
    fig.text(0.65, 0.6, "Previous reader", fontsize=10.5, color="#565650")
    fig.text(0.91, 0.555, "19", fontsize=19, weight="bold", ha="right", color="#8d4036")
    fig.text(0.65, 0.37, "Revised reader", fontsize=10.5, color="#26594d")
    fig.text(0.91, 0.325, "13", fontsize=19, weight="bold", ha="right", color="#26594d")
    fig.savefig(path, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
