"""Reconstruct both games from the original JPEGs, receipts and documented rules."""
from argparse import ArgumentParser
import json
from itertools import groupby
from pathlib import Path
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess import GRIDS, assess_run, read


def camera_grid(folder, course):
    if course == "full_window":
        return GRIDS["full_window"]
    first = read(folder / "pictures.json")[0]["image"]
    with Image.open(folder / "pictures" / (first + ".jpg")) as raw:
        image = raw.convert("RGB")
    def runs(pixels):
        field = [g - max(r, b) > 60 for r, g, b in pixels]
        spans = [list(group) for value, group in groupby(enumerate(field), key=lambda p: p[1]) if value]
        starts = [span[0][0] for span in spans if len(span) >= 45]
        if len(starts) != 8 or len({b-a for a, b in zip(starts, starts[1:])}) != 1:
            raise ValueError("The opening does not show eight evenly spaced field cells")
        return starts[0] - 1, starts[1] - starts[0]
    # Two empty strips of the registered opening, across the top row and left column.
    x, dx = runs([image.getpixel((col, 122)) for col in range(image.width)])
    y, dy = runs([image.getpixel((260, row)) for row in range(image.height)])
    if dx != dy:
        raise ValueError("The reviewed squares have different width and height")
    return x, y, dx


def compare(root, course="fixed_depth", entrants=None):
    entrants = entrants or {
        "release": read(HERE.parent / "builds.json")["release"],
        "trial": read(HERE.parent / "visible-brackets/dispatch/package.json"),
    }
    results = {}
    for name, ids in entrants.items():
        grid = camera_grid(root / name, course)
        row = assess_run(root / name, ids, grid)
        if row["first"]["board"].count("B") != 2 or row["first"]["board"].count("W") != 2:
            raise ValueError("The opening count does not match its four pictured discs")
        results[name] = dict(row, review_grid=list(grid))
    starts = [(row["seed"], row["first"]["image"]) for row in results.values()]
    if len(set(starts)) != 1:
        raise ValueError("Entrants received different seeds or opening images")
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--course", choices=("fixed_depth", "full_window", "fixed_fresh"), default="fixed_depth")
    cli.add_argument("--lookahead", action="store_true")
    args = cli.parse_args()
    ids = read(HERE / "lookahead/builds.json") if args.lookahead else None
    args.output.write_text(json.dumps(compare(args.root, args.course, ids), indent=2) + "\n")
