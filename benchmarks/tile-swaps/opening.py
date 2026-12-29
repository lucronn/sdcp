"""Check the production decision path on a photographed 5 by 6 swap board."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw


GRID = ("00103", "21232", "32101", "03213", "10320", "23102")
COLORS = ("#f76540", "#31b3ed", "#39c78d", "#ae64e2")
GOAL = "Swap neighboring pieces. Make lines of three or more tiles of one color in a row or column."
RULES = {
    "click": "Click a piece and then click a neighboring one to exchange them.",
    "drag": "Drag one tile onto its neighbor to trade places.",
}


def photo(board=GRID, highlight=None):
    image = Image.new("RGB", (432, 336), "#161b23")
    pen = ImageDraw.Draw(image)
    for row, line in enumerate(board):
        for col, tile in enumerate(line):
            if tile == ".":
                continue
            x, y = 116 + col * 48, 48 + row * 48
            pen.rounded_rectangle((x - 19, y - 19, x + 19, y + 19), 7, fill=COLORS[int(tile)])
            if (col, row) == highlight:
                pen.rectangle((x - 22, y - 22, x + 22, y + 22), outline="white", width=2)
    out = BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue()


def request(mode, data, tick=4, *, ack=None):
    from gga.protocol import Observation

    return Observation(
        data, tick / 20,
        info=dict(controls=RULES[mode], description=GOAL, width=432, height=336,
                  fps=20, grid_frames=4, max_steps=200, remaining_s=30-tick/20),
        frames=[(n / 20, data) for n in range(tick-3, tick+1)],
        held=dict(keys=[], buttons=[], pointer=None), frame=tick, last_action=ack or {},
    )


def run(build):
    from agent import Agent
    from gga.protocol import tools, validate

    data = photo()
    result = {"notebook": sha256((build/"sdcp-contest.ipynb").read_bytes()).hexdigest(),
              "picture": sha256(data).hexdigest(), "actions": {}}
    for mode in RULES:
        reply = Agent().step(request(mode, data), tools(432, 336))
        validate(reply.tool, reply.params, 432, 336)
        result["actions"][mode] = [reply.tool, reply.params]
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("build", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.build.resolve()/"modules"), str(args.kit.resolve())]
    results = run(args.build)
    with args.output.open("x") as out:
        print(json.dumps(results, indent=2), file=out)
    print(results)
