"""Compare the first delivered views, before either organizer received its first move."""

from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from survey_review import photo


def first_view(root):
    first = json.loads((root / "pictures.json").read_bytes())[0]
    seconds, digest = min(first["recent"])
    with (root / "turns.jsonl").open() as stream:
        first_decision = json.loads(next(stream))
    assert seconds < first_decision["seconds"] == first["seconds"]
    with photo(root, digest) as original:
        assert original.size == (1000, 760)
        # Inside the pictured game, below the horizon. No timer or window borders.
        field = np.asarray(original.crop((200, 380, 800, 680)), dtype=np.int16)
    floor = np.all(np.abs(field[1:] - 220) <= 17, axis=2)
    heights = np.where(floor.any(axis=0), 1 + floor.argmax(axis=0), len(field))
    info = {
        "seed": json.loads((root / "practice.json").read_bytes())["seed"],
        "camera_seconds": seconds,
        "first_decision_seconds": first["seconds"],
        "opening_jpeg": digest,
        "five_center_heights_px": heights[298:303].tolist(),
        "median_center_rgb": np.median(field[0, 298:303], axis=0).astype(int).tolist(),
    }
    return info, heights


def compare(earlier, later):
    left, before = first_view(earlier)
    right, after = first_view(later)
    delta = np.abs(after-before)
    return {
        "earlier": left, "later": right, "same_seed": left["seed"] == right["seed"],
        "same_opening_jpeg": left["opening_jpeg"] == right["opening_jpeg"],
        "columns": len(delta),
        "columns_within_two_pixels": int(np.count_nonzero(delta <= 2)),
        "columns_differing_by_eight_or_more": int(np.count_nonzero(delta >= 8)),
        "mean_absolute_wall_edge_difference_px": float(delta.mean()),
    }


def preview(roots, result, output, labels):
    font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
    heading, label = (ImageFont.truetype(str(font), size) for size in (35, 23))
    canvas = Image.new("RGB", (918, 574), "#142329")
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 12), "Opening camera before the first move", font=heading, fill="#f4f0e8")
    for x, name, root, info in zip((20, 465), labels, roots, (result["earlier"], result["later"]), strict=True):
        draw.text((x, 72), name, font=label, fill="#b1dfd4")
        with photo(root, info["opening_jpeg"]) as img:
            viewport = img.crop((200, 80, 800, 680)).resize((424, 424), Image.Resampling.LANCZOS)
        canvas.paste(viewport, (x, 110))
        draw.text((x, 541), f"Center wall height   {info['five_center_heights_px'][2]} px",
                  font=label, fill="#f4f0e8")
    canvas.save(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier", type=Path)
    cli.add_argument("later", type=Path)
    cli.add_argument("--preview", type=Path)
    cli.add_argument("--labels", nargs=2, default=("Earlier game", "Later game"))
    args = cli.parse_args()
    result = compare(args.earlier, args.later)
    if args.preview:
        preview((args.earlier, args.later), result, args.preview, args.labels)
    print(json.dumps(result, indent=2))
