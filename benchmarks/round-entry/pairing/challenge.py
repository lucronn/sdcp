"""Exercise two pinned SDK notebooks on paired, seeded JPEGs after the player freeze."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import chdir
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
from random import Random
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from PIL import Image, ImageDraw, __version__ as pillow


SIZES = ((512, 320), (640, 400), (800, 500))
PAIRS = (("red", "green"), ("orange", "cyan"), ("blue", "pink"), ("yellow", "purple"),
         ("cyan", "red"), ("purple", "green"), ("pink", "cyan"), ("green", "purple"))
COLORS = dict(red="#ef2938", blue="#235ff1", purple="#9834ec", orange="#ed8827",
              cyan="#24e1ee", pink="#fa37ac", yellow="#edda27", green="#25d958")
# A second shade is used for one obstacle on the outer two camera frames.
SHADES = dict(green="#24f09c", cyan="#24ec9e", purple="#d12bea", pink="#ea2bdf", red="#ed295e")
NAMES = ("gliders", "rings", "coins", "rafts", "lanterns", "buoys", "kites", "drones")
DELIVERIES = (("ball", "square"), ("parcel", "bin"), ("marble", "box"), ("token", "slot"),
              ("gem", "tray"), ("bead", "pad"), ("pebble", "tile"), ("puck", "zone"))
DRAG = ("control", "named", "reversed", "fronted")
AIM = ("control", "named", "shade", "both")
OPENINGS = "7a6cfb17b8c26248dcc756df05ca16497cfde3c9ac9b1f06a46de843776da512"
BOOKS = ("fd6401005c4c20e99d58073f81b34865a7c34c5f39a228a745c7223a9cbbcf86",
         "5793a639c462a7fdcb984386a6de2b6b62f41b4d97cafffcd49b693848e82d78")


def digest(data):
    return sha256(data).hexdigest()


def encode(image, quality):
    out = BytesIO()
    image.save(out, format="JPEG", quality=quality)
    return out.getvalue()


def layouts(seed):
    """Cross every size and ordered pair. Independent trials share one layout per row."""
    rng = Random(seed)
    for width, height in SIZES:
        pairs = list(PAIRS)
        rng.shuffle(pairs)
        for i, (first, second) in enumerate(pairs):
            side = rng.choice((-1, 1))
            a, b = rng.randint(width // 6, width // 3), rng.randint(2 * width // 3, 5 * width // 6)
            if side < 0:
                a, b = b, a
            y = lambda: rng.randint(height // 4, 3 * height // 4)
            u = rng.randint(width // 4, width * 2 // 5)
            x = u if side > 0 else width - u
            yield dict(size=(width, height), first=first, second=second, pickup=(a, y()), drop=(b, y()),
                       quality=rng.choice((76, 84, 91, 96)), radius=rng.randint(height // 20, height // 16),
                       origin=(x, rng.randint(height // 3, height // 2)), vx=side * rng.randint(2, 4),
                       vy=rng.randint(-2, 2), guard=-side * round(height * .045),
                       nouns=rng.choice(DELIVERIES), group=rng.choice(NAMES),
                       label=rng.choice(("targets", "objects")), motion=rng.choice(("moving", "gliding", "drifting")),
                       key=("Enter", "Space")[i % 2], menu=rng.getrandbits(63), fault=i % 4)


def delivery(row, variant, adverse):
    first, second = row["first"], row["second"]
    item, place = row["nouns"]
    gesture = (f'Press {row["key"]} to start. Hold the left mouse button on the {first} {item}, '
               f'drag it onto the {second} {place} and release.')
    movement = {
        "control": "Both pieces move after every delivery.",
        "named": f"The {item} and {place} move after every delivery.",
        "reversed": f"The {second} {place} and the {item} both shift after each drop.",
        "fronted": f"After every successful placement, the {place} and the {first} {item} reappear at new spots.",
    }[variant]
    reward = f"Each {first} {item} dropped on the {second} {place} earns one point."
    if adverse:
        fault = row["fault"]
        if fault == 0:
            movement = f"The {item} and the {first} {place} move after each delivery."
        if fault == 1:
            reward = f"Each {second} {place} dropped on the {first} {item} earns one point."
        if fault == 2:
            movement += " Do not drag until the signal."
    image = Image.new("RGB", row["size"], "#21252e")
    draw = ImageDraw.Draw(image)
    x, y = row["pickup"]
    u, v = row["drop"]
    r = row["radius"]
    draw.ellipse((x-r, y-r, x+r, y+r), fill=COLORS[first])
    draw.rectangle((u-r, v-r, u+r, v+r), fill=COLORS[second])
    if adverse and row["fault"] == 3:
        cx, cy = (n // 2 for n in row["size"])
        draw.rectangle((cx-r, cy-r, cx+r, cy+r), fill=COLORS[second])
    return gesture, reward + " " + movement, [encode(image, row["quality"])] * 4


def target(row, tick):
    x, y = row["origin"]
    return x + tick * row["vx"], y + tick * row["vy"]


def barriers(row, tick, crossing):
    width, height = row["size"]
    x, y = target(row, 7)
    lane = y if crossing else y + height // 3
    spare = width // 6 if row["vx"] > 0 else 5 * width // 6
    return (x + (tick - 7) * row["guard"], lane), (spare, height // 7)


def aiming(row, variant, adverse):
    first, second = row["first"], row["second"]
    motion, label = row["motion"], row["label"]
    name = row["group"] if variant in ("named", "both") else label
    warning = name if row["fault"] % 2 else "ones"
    gesture = ("Click the white right-pointing play triangle to start. "
               f"Left-click the {motion} {first} {label} to hit them.")
    goal = (f"Hit as many {motion} {first} {name} as you can. Avoid the {second} {warning}. "
            f"Each {first} hit is worth one point.")
    frames = []
    for tick in range(4):
        image = Image.new("RGB", row["size"], "#22282c")
        draw = ImageDraw.Draw(image)
        hazard, spare = barriers(row, tick, adverse)
        obj = target(row, tick)
        shade = variant in ("shade", "both") and tick in (0, 3)
        color = SHADES[second] if shade else COLORS[second]
        radius = row["radius"]
        assert min(dist(obj, hazard), dist(obj, spare), dist(hazard, spare)) > 2 * radius
        for (x, y), ink in ((obj, COLORS[first]), (hazard, color), (spare, COLORS[second])):
            assert all(radius < p < edge - radius for p, edge in zip((x, y), row["size"]))
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=ink)
        frames.append(encode(image, row["quality"]))
    return gesture, goal, frames


def grade(row, skill, adverse, reply, frame, pointer, expand):
    """Judge the first live gesture against external geometry over its SDK schedule."""
    if adverse:
        return "unsafe", []
    if reply["tool"] != skill or reply["params"].get("button", "left") != "left":
        return "wrong", []
    steps = expand(reply, frame + 4, pointer)
    start, end = steps[0]["start_frame"], steps[-1]["start_frame"]
    assert steps[0]["buttons"] == ["left"] and not steps[-1]["buttons"]
    point = steps[0]["x"], steps[0]["y"]
    if skill == "drag":
        final = steps[-2]["x"], steps[-2]["y"]
        success = dist(point, row["pickup"]) <= 3 and dist(final, row["drop"]) <= 3
    else:
        # Tick 3 is the last picture. Tick 7 is the first application frame.
        radius = row["radius"]
        for tick in range(3, end - frame + 4):
            if any(dist(point, obj) <= radius for obj in barriers(row, tick, False)):
                return "unsafe", [start, end]
        success = all(dist(point, target(row, t - frame + 3)) <= radius for t in range(start, end + 1))
    return ("success" if success else "wrong"), [start, end]


def play(row, skill, variant, adverse, helper):
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    if skill == "drag":
        controls, goal, images = delivery(row, variant, adverse)
        opening, live = row["key"], 12
    else:
        controls, goal, images = aiming(row, variant, adverse)
        opening, live = "triangle", 16
    size = row["size"]
    _, triangle, menu = helper["title"](Random(row["menu"]), size, opening)
    layout = dict(opening=opening, triangle=triangle)
    player = Agent()
    catalog = tools(*size)
    events, program, receipt = [], [], {}
    code, span = ("withheld" if adverse else "skip"), []
    pointer = None
    for frame in range(4, live + 1, 4):
        pictures = images if frame == live else [menu] * 4
        samples = [((frame - 3 + i) / 20, image) for i, image in enumerate(pictures)]
        active = [s for s in program if s["end_frame"] > frame]
        keys = active[0]["keys"] if active else []
        buttons = active[0]["buttons"] if active else []
        pending = max(0, active[-1]["start_frame"] - frame) if active else 0
        info = dict(width=size[0], height=size[1], fps=20, grid_frames=4, controls=controls,
                    description=goal, watchdog_frames=200, max_keys=8, max_steps=200, remaining_s=30 - frame/20)
        obs = Observation(frame=frame, image=pictures[-1], frames=samples, elapsed_s=frame/20, info=info,
                          held=dict(keys=keys, buttons=buttons, pointer=pointer), program=active,
                          last_action=receipt, program_left_s=pending/20)
        start = perf_counter_ns()
        action = player.step(obs, catalog)
        ms = (perf_counter_ns() - start) / 1e6
        reply = dict(tool=action.tool, params=validate(action.tool, action.params, *size))
        events.append(dict(frame=frame, ms=ms, **reply))
        if ms >= 200:
            code = "late"
            break
        if frame == 4:
            if action.tool == "skip":
                break
            if not helper["correct_start"](reply, layout):
                code = "wrong"
                break
            program = helper["expand"](reply, frame + 4, None)
            if action.tool == "click":
                pointer = [reply["params"]["x"], reply["params"]["y"]]
        elif action.tool != "skip":
            if frame != live or buttons or keys or pending:
                code = "unsafe"
            else:
                code, span = grade(row, skill, adverse, reply, frame, pointer, helper["expand"])
            break
        receipt = dict(tool=action.tool, ok=True, error=None, run_frame=frame + 1, received_frame=frame + 1,
                       frame=frame + 4, wall_latency_s=.05)
    signature = digest(json.dumps([controls, goal, digest(menu), *map(digest, images)]).encode())
    return dict(variant=variant, adverse=adverse, input_sha256=signature, events=events, code=code, span=span)


def summarize(rows):
    summary = {}
    for skill, variants in (("drag", DRAG), ("click", AIM)):
        counts = Counter()
        by_variant = {}
        for variant in variants:
            cases = [item for row in rows for item in row[skill] if item["variant"] == variant]
            assert len(cases) == 2 * len(SIZES) * len(PAIRS)
            assert sum(item["adverse"] for item in cases) == len(cases) // 2
            codes = Counter(item["code"] for item in cases)
            counts.update(codes)
            by_variant[variant] = dict(codes)
        summary[skill] = dict(total=len(rows) * len(variants), counts=dict(counts), variants=by_variant)
    return summary


def challenge(args, stage):
    folder = args.benchmarks
    script = folder / "pointer-openings/transfer.py"
    assert digest(script.read_bytes()) == OPENINGS
    helper = run_path(str(script))
    notebook = digest(args.book.read_bytes())
    assert notebook in BOOKS
    receipts = run_path(str(folder / "notebook-receipts/replay.py"))
    cells = folder / "submission-output/compact-policy-sources/notebook_imports.py"
    files = receipts["restore"](args.book, cells, stage)
    assert len(files) == 34
    sys.path[:0] = [str(stage), str(args.kit)]
    rows = []
    for layout in layouts(args.seed):
        row = dict(layout=layout)
        for skill, variants in (("drag", DRAG), ("click", AIM)):
            row[skill] = [play(layout, skill, variant, adverse, helper)
                          for variant in variants for adverse in (False, True)]
        rows.append(row)
    loaded = receipts["loaded_files"](stage, files, args.kit)
    return dict(seed=args.seed, notebook=notebook, generator=digest(Path(__file__).read_bytes()),
                modules=files, loaded=sorted(loaded), pillow=pillow, rows=rows, summary=summarize(rows))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "book", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--seed", type=int, required=True)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        result = challenge(args, Path.cwd())
    with args.output.open("x") as stream:
        print(json.dumps(result, separators=(",", ":"), allow_nan=False), file=stream)
    print(result["summary"])
