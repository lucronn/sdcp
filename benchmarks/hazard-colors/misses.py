"""Find the unsupported exclusion tracks in the saved abstentions."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageChops, ImageDraw


def clean(case, palette, paths):
    """Reconstruct the last view immediately before the generator's JPEG encoding."""
    image = Image.new("RGB", case["size"], "#202835")
    draw = ImageDraw.Draw(image)
    objects = [(case["large"], case["primary"]), (case["small"], case["clear"]), *paths]
    colors = [case["target"], case["target"], *case["forbidden"]]
    for (radius, path), color in zip(objects, colors, strict=True):
        x, y = path[3]
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=palette[color])
    return image.convert("HSV")


def inspect(case, channel, palette):
    from agent import Agent, component_boxes, hue_mask
    from gga.protocol import Observation, tools
    from targeting import color_regions, thumbnail, tracks

    key, packet = next(channel["packets"](case, palette))
    assert key == "open" and channel["snapshot"](packet) == case[key]["images"]
    size = tuple(case["size"])
    reply = Agent().step(Observation(**packet), tools(*size))
    assert reply.tool == case[key]["tool"] == "skip"
    times = (1, 3, 4)
    images = [thumbnail(packet["frames"][i-1][1], size) for i in times]
    assert images[-1].size == size
    original = clean(case, palette, channel["hazards"](case, key))
    outliers = []
    for color in case["forbidden"]:
        history = [color_regions(image, size, color, hue_mask, component_boxes, hazard=True)
                   for image in images]
        missing = [point for point, fits in tracks(history, times, 4, size) if not fits]
        if not missing:
            continue

        def mask(image):
            bright = image.getchannel("V").point([0] * 70 + [255] * 186)
            return ImageChops.darker(hue_mask(image, color), bright)

        source, received = mask(original), mask(images[-1])
        for bounds in component_boxes(received):
            left, top, right, bottom = bounds
            center = ((left + right) / 2, (top + bottom) / 2)
            if any(point[:2] == center for point in missing):
                outliers.append(dict(color=color, bounds=bounds, before=source.crop(bounds).histogram()[255],
                                     after=received.crop(bounds).histogram()[255]))
    return dict(seed=str(case["seed"]), size=size, unsupported=outliers)


def report(args):
    trial = json.loads(args.trial.read_bytes())
    source = Path(__file__).with_name("trials.py")
    assert sha256(source.read_bytes()).hexdigest() == trial["referee"]
    channel = run_path(str(source))
    _, generator, _, _ = channel["sources"](args.benchmarks.resolve())
    build = json.loads((args.build / "build.json").read_bytes())
    assert build["notebook"] == trial["notebook"]
    modules = args.build.resolve() / "modules"
    for name, digest in build["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == digest
    sys.path[:0] = [str(modules), str(args.kit.resolve())]
    return [inspect(case, channel, generator.COLORS) for case in trial["windows"]
            if case["open"]["tool"] == "skip"]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "benchmarks", "trial"):
        cli.add_argument(name, type=Path)
    print(json.dumps(report(cli.parse_args()), indent=2))
