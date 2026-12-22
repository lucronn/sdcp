"""Check the two frozen readers against independently measured camera locations."""

from argparse import ArgumentParser
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from referee import opening_bounds


def load_reader(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def compare(picture, reference, modules):
    gray = np.asarray(picture.convert("L"), dtype=np.int16)
    xs, ys = reference
    result = {}
    for name, module in modules.items():
        grid = module.opening_grid(gray)
        shape = [len(grid.xs) - 1, len(grid.ys) - 1] if grid is not None else None
        expected = [len(xs) - 1, len(ys) - 1]
        error = None
        if shape == expected:
            error = max(
                max(
                    abs(point - target)
                    for point, target in zip(
                        (grid.center(row, col)["x"], grid.center(row, col)["y"]),
                        ((xs[col] + xs[col + 1]) / 2, (ys[row] + ys[row + 1]) / 2),
                        strict=True,
                    )
                )
                for row in range(shape[1])
                for col in range(shape[0])
            )
        result[name] = dict(shape=shape, largest_center_error_px=error)
    return result


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("trial", type=Path)
    cli.add_argument("opening", type=Path)
    cli.add_argument("--archive-transforms", action="store_true")
    args = cli.parse_args()
    modules = {
        role: load_reader(getattr(args, role), "released_grid_" + role)
        for role in ("release", "trial")
    }
    with Image.open(args.opening) as image:
        original = image.convert("RGB")
    reference = opening_bounds(np.asarray(original, dtype=np.int16))
    cases = {}
    transforms = [(1.0, 0, 0)]
    if args.archive_transforms:
        transforms += [(1.0, 83, 57), (0.75, 37, 21), (1.25, 59, 33)]
    for factor, dx, dy in transforms:
        data = original.resize(
            (round(original.width * factor), round(original.height * factor)),
            Image.Resampling.BILINEAR,
        )
        canvas = Image.new("RGB", (data.width + dx, data.height + dy), (226, 223, 204))
        canvas.paste(data, (dx, dy))
        spatial = tuple(
            [value * factor + offset for value in axis]
            for axis, offset in zip(reference, (dx, dy), strict=True)
        )
        cases[f"{factor:g}x+{dx}+{dy}"] = compare(canvas, spatial, modules)
    print(json.dumps(cases, indent=2))


if __name__ == "__main__":
    main()
