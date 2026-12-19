"""Show real game lettering beside the two contestants' readings."""

from hashlib import sha256

import matplotlib.pyplot as plt
from PIL import Image

from optical import HERE, development, fields, field, load, readers


def draw():
    old, new = readers()
    path, x, _, _ = development()[1]
    rows = [(path, x)]
    requested = {96, 159}
    changes = {
        r["mask"]
        for r in load(HERE / "archived-readings.json")["changed"]
        if r["group"] == "iron" and r["printed"] in requested
    }
    for _, path, x, _, printed, _ in fields["samples"]():
        if (
            printed in requested
            and sha256(field(path.read_bytes(), x).tobytes()).hexdigest() in changes
        ):
            rows.append((path, x))
            requested.remove(printed)
    assert not requested
    fig = plt.figure(figsize=(7.6, 3.75), facecolor="white")
    fig.text(
        0.055,
        0.90,
        "Cavebots / Reading the resource counter",
        fontsize=18,
        weight="bold",
    )
    for pos, title in ((0.055, "Game picture"), (0.61, "Installed"), (0.81, "Trial")):
        fig.text(pos, 0.75, title, fontsize=12)
    for i, (path, x) in enumerate(rows):
        raw = path.read_bytes()
        mask = field(raw, x)
        with Image.open(path) as image:
            board = image.convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)
        left = 650 if x == 749 else 328
        crop = board.crop((left, 495, left + 190, 526))
        y = 0.557 - i * 0.185
        ax = fig.add_axes([0.055, y, 0.48, 0.145])
        ax.imshow(crop, interpolation="nearest", aspect="auto")
        ax.set_axis_off()
        for pos, val in ((0.62, old(mask, 0)), (0.82, new(mask, 0))):
            fig.text(pos, y + 0.04, str(val), fontsize=20, weight="bold")
    score = load(HERE / "archived-readings.json")["archived"]
    fig.text(
        0.055,
        0.075,
        f"{score['fields']} distinct archived fields  ·  {score['parent_correct']} correct before, {score['trial_correct']} after",
        fontsize=11,
    )
    fig.savefig(HERE / "counter-readings.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    draw()
