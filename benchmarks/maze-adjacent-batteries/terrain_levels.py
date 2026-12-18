"""Recompute the tile color measurement from the three original March pictures."""
import json
import sys
from PIL import Image, ImageChops
from check import HERE, packed


def values():
    data = packed(HERE / "march-trial.json.gz")
    rows = {r["frame"]: r for r in data["decisions"]}
    result = json.loads((HERE / "results.json").read_text())
    disagreement = next(c for c in result["pairs"]["march"]["trial"]["changes"] if c["inconsistent_terrain"])
    witness = disagreement["inconsistent_terrain"]
    tile, = witness["changed_tiles"]
    measured = []
    for frame in (disagreement["frame"], witness["frame"], witness["restored_frame"]):
        r = rows[frame]
        with Image.open(HERE / "pictures" / (r["image_sha256"] + ".jpg")) as raw:
            w, h = raw.size
            side = min(w / 30, h / 22)
            x, y = (w - 30*side)/2, (h - 20*side)/2
            board = raw.convert("RGB").resize((720, 480), Image.Resampling.BILINEAR,
                                              box=(x, y, x + 30*side, y + 20*side))
            red, green, blue = board.split()
            green_mask = green.point([255 if v > 63 else 0 for v in range(256)])
            blue_margin = ImageChops.subtract(blue, red).point([255 if v > 21 else 0 for v in range(256)])
            mask = ImageChops.darker(green_mask, blue_margin)
            level = mask.resize((30, 20), Image.Resampling.BOX).tobytes()[tile]
            measured.append(dict(frame=frame, tile=tile, level=level, pictured_class=r["maze_tiles"][tile]))
    return measured


def draw(measured):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    rows = {r["frame"]: r for r in packed(HERE / "march-trial.json.gz")["decisions"]}
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 2.8))
    for ax, item, title in zip(axes, measured, ("Before", "Pickup message", "After"), strict=True):
        row = rows[item["frame"]]
        with Image.open(HERE / "pictures" / (row["image_sha256"] + ".jpg")) as raw:
            w, h = raw.size
            side = min(w / 30, h / 22)
            x = (w-30*side)/2 + (item["tile"] % 30)*side
            y = (h-20*side)/2 + (item["tile"] // 30)*side
            crop = (round(x-2.0*side), round(y-.7*side), round(x+3.0*side), round(y+1.7*side))
            ax.imshow(raw.crop(crop), interpolation="nearest")
            ax.add_patch(Rectangle((x-crop[0], y-crop[1]), side, side, fill=False,
                                   edgecolor="#52cde0", linewidth=1))
        ax.set_title(title, loc="left", fontsize=11)
        ax.set_xlabel(f'{row["seconds"]:.1f} s  ·  Wall-color reading {item["level"]}')
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle("The pickup message changes the tile reading", x=.025, ha="left", fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, .91))
    fig.savefig(HERE / "pickup-message.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    measured = values()
    assert [(r["level"], r["pictured_class"]) for r in measured] == [(39, "."), (71, "#"), (39, ".")]
    if sys.argv[1:] == ["--figure"]:
        draw(measured)
    print(json.dumps(measured))
