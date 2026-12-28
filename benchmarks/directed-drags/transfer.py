"""Compare two frozen notebooks on fresh, paired static drag layouts."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
from multiprocessing import get_context
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw, __version__ as pillow_version

import assignments
from assignments import COLORS, CONTROL, FPS, GRID, digest, participant, play


TRIAL = "dc80406f5258e4459cfd81596d437bf0e9db724d894124864bf05bc228174742"
OBJECTS = (("parcel", "locker"), ("marble", "cup"), ("coin", "slot"),
           ("badge", "holder"), ("letter", "mailbox"), ("bead", "tray"))
CONTROLS = "Mouse"


@contextmanager
def frozen(build, kit, expected):
    modules = build.resolve() / "modules"
    receipt = json.loads((build / "build.json").read_bytes())
    if digest(build / "sdcp-contest.ipynb") != expected or receipt["notebook"] != expected:
        raise ValueError("Frozen notebook digest mismatch")
    if {p.name: digest(p) for p in modules.glob("*.py")} != receipt["files"]:
        raise ValueError("Module digest mismatch")
    ctx = get_context("spawn")
    channel, remote = ctx.Pipe()
    worker = ctx.Process(target=participant, args=(remote, modules, kit.resolve()))
    worker.start()
    remote.close()
    try:
        yield channel
        channel.send(None)
    finally:
        channel.close()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.terminate()
            worker.join()
    if worker.exitcode:
        raise RuntimeError("Participant failed")


def scene(rng, source, target):
    width, height = rng.randint(360, 980), rng.randint(300, 760)
    image = Image.new("RGB", (width, height), "#202835")
    draw = ImageDraw.Draw(image)
    others = rng.sample([c for c in COLORS if c not in (source, target)], rng.randint(1, 5))
    sprites = []
    for color in (source, target, *others):
        radius = rng.randint(10, 28)
        shape = rng.choice(("ellipse", "rectangle", "diamond"))
        margin = radius + 6
        for _ in range(200):
            x, y = rng.randint(margin, width - margin), rng.randint(margin, height - margin)
            if all(max(abs(x-s["x"]), abs(y-s["y"])) > radius + s["radius"] + 8 for s in sprites):
                break
        else:
            raise RuntimeError("No clear space")
        sprites.append(dict(color=color, shape=shape, x=x, y=y, radius=radius))
        if shape == "diamond":
            draw.polygon([(x-radius, y), (x, y-radius), (x+radius, y), (x, y+radius)], fill=COLORS[color])
        else:
            getattr(draw, shape)((x-radius, y-radius, x+radius, y+radius), fill=COLORS[color])
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=86)
    return image.size, sprites, buffer.getvalue()


def inside(sprite, x, y):
    dx, dy = abs(x - sprite["x"]), abs(y - sprite["y"])
    r = sprite["radius"]
    if sprite["shape"] == "diamond":
        return dx + dy <= r
    if sprite["shape"] == "rectangle":
        return max(dx, dy) <= r
    return dx * dx + dy * dy <= r * r


def score(replies, sprites):
    drags = [r["params"] for r in replies if r["tool"] == "drag"]
    result = "abstained" if all(r["tool"] == "skip" for r in replies) else "wrong"
    if drags:
        p = drags[0]
        if (p.get("button", "left") == "left" and inside(sprites[0], p["x"], p["y"])
                and inside(sprites[1], p["x2"], p["y2"])):
            result = "hit"
    return dict(result=result, replies=replies, duplicates=max(0, len(drags) - 1),
                unexpected=sum(r["tool"] not in ("drag", "skip") for r in replies),
                late=sum(r["ns"] * FPS >= GRID * 1e9 for r in replies))


def summarize(rows):
    counts = Counter(r["result"] for r in rows)
    return dict(episodes=len(rows), decisions=sum(len(r["replies"]) for r in rows),
                hits=counts["hit"], abstentions=counts["abstained"], wrong=counts["wrong"],
                **{key: sum(r[key] for r in rows) for key in ("duplicates", "late", "unexpected")})


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("control", "trial", "kit", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=int, default=2026122807)
    args = parser.parse_args()
    sys.path.insert(0, str(args.kit.resolve()))
    rng = Random(args.seed)
    pairs = list(permutations(COLORS, 2)) * 2
    rng.shuffle(pairs)
    episodes = []
    with frozen(args.control, args.kit, CONTROL) as control, frozen(args.trial, args.kit, TRIAL) as trial:
        for source, target in pairs:
            size, sprites, jpeg = scene(rng, source, target)
            item, receiver = rng.choice(OBJECTS)
            description = f"Drag the {source} {item} into the {target} {receiver}."
            episode = dict(size=size, sprites=sprites, jpeg=sha256(jpeg).hexdigest(), description=description)
            for name, player in (("control", control), ("trial", trial)):
                episode[name] = score(play(player, size, jpeg, description, CONTROLS), sprites)
            episodes.append(episode)
    summary = {name: summarize([e[name] for e in episodes]) for name in ("control", "trial")}
    report = dict(seed=args.seed, control=CONTROL, trial=TRIAL, controls=CONTROLS, fps=FPS, grid=GRID,
                  referee=digest(Path(__file__)), assignments=digest(Path(assignments.__file__)),
                  python=sys.version.split()[0], pillow=pillow_version,
                  sdk={n: digest(args.kit / "gga" / n) for n in ("protocol.py", "inputs.py", "lockstep.py")},
                  summary=summary, episodes=episodes)
    with args.output.open("x") as output:
        print(json.dumps(report, indent=2), file=output)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
