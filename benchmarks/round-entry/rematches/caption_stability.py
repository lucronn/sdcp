"""Replay each opening after a second JPEG encode, with the same words and geometry."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image


QUALITIES = (70, 75, 80, 85, 88, 90, 92, 94, 96, 97, 99, 100)


def encode(raw, quality):
    output = BytesIO()
    with Image.open(BytesIO(raw)) as source:
        source.save(output, "JPEG", quality=quality)
    return output.getvalue()


def start(original, quality=None):
    sample = deepcopy(original)
    if quality is not None:
        recoded = {raw: encode(raw, quality) for raw in {jpeg for _, jpeg in sample.frames}}
        sample.image = recoded[sample.image]
        sample.frames = [(stamp, recoded[jpeg]) for stamp, jpeg in sample.frames]
    action = agent.Agent().step(sample, tools(sample.info["width"], sample.info["height"]))
    assert (action.tool, action.params) in (("press_key", {"key": "Space"}), ("skip", {}))
    return action.tool == "press_key"


def measure(modules, root):
    build = json.loads((modules.parent / "build.json").read_bytes())
    for name, pin in build["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == pin
    helpers = run_path(str(root / "contrast/probe_openings.py"), init_globals=dict(Observation=Observation))
    prior = json.loads((root / "resolve/starts18.json").read_bytes())
    parent = json.loads((root / "caption/build.json").read_bytes())
    assert parent["previous"] == prior["notebook"]
    pairing = json.loads((root / "pairing/build.json").read_bytes())
    assert pairing["previous"] == parent["notebook"] == "fd6401005c4c20e99d58073f81b34865a7c34c5f39a228a745c7223a9cbbcf86"
    assert build["previous"] == pairing["notebook"] == "5793a639c462a7fdcb984386a6de2b6b62f41b4d97cafffcd49b693848e82d78"
    assert build["notebook"] == "d1c47f31d6fab97a9f26d570fa1c93eca1c57a68d3c3b5c2021008dc1aa5ca14"
    rounds = [*prior["order"], "resolve"]
    assert len(set(rounds)) == len(rounds) == 18
    cases = []
    for family in ("runner", "drag", "discs"):
        for tag in rounds:
            first = helpers["opening"](root / tag / "fresh", family)
            original = start(first)
            responses = [start(first, quality) for quality in QUALITIES]
            cases.append(dict(game=family, series=tag, original=original, recoded=responses,
                              jpeg=sha256(first.image).hexdigest(),
                              different=sum(answer != original for answer in responses)))
    return dict(notebook=build["notebook"], qualities=QUALITIES,
                originals=sum(case["original"] for case in cases),
                unstable=sum(case["different"] > 0 for case in cases),
                changed=sum(case["different"] for case in cases), cases=cases)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "root"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools

    print(json.dumps(measure(args.modules, args.root), indent=2))
