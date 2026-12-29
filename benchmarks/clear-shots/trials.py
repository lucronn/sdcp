"""Evaluate simultaneous targets with the player's four pictures isolated from the referee."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
from math import ceil, cos, dist, pi, sin
from pathlib import Path
from random import Random
from runpy import run_path
import sys

from PIL import Image, ImageDraw, __version__ as pillow_version


SOURCES = {
    "unfamiliar-game-coverage/target_trials.py": "df317028c0ceb9fa71d9f946725650028326137ac9843a1ad1aa5b91163fcef8",
    "directed-drags/transfer.py": "78c6819ff59a7124f0540ed0d6f647b40a90c80b16d1e3ae5a233f7e1d1ac2ff",
    "directed-drags/assignments.py": "bc3285a2bbf0da7ed4d247da9f38647ac53eaa4e70406965fa43a7591b757857",
    "target-exclusions/trials.py": "07390ce4e8b7b154f4239bb1567a2163468120005ec2759fac9f43b0a592d22a",
    "submission-output/compact-policy-sources/notebook_imports.py":
        "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
}
BUSY = ("held_key", "held_button", "active_program", "absent")


def crossing(rng, size, radius, meet):
    """One target reaches a point that the forbidden object visits two or four frames ahead."""
    angle = rng.uniform(0, 2 * pi)
    direction = angle + pi + rng.uniform(-.85, .85)
    speed = radius * rng.uniform(.35, .56)
    other_speed = radius * (rng.uniform(.95, 1.16) if meet == 2 else rng.uniform(.27, .54))
    paths = []
    for heading, step, arrival in ((angle, speed, 4), (direction, other_speed, meet)):
        dx, dy = round(step * cos(heading)), round(step * sin(heading))
        paths.append([((t - arrival) * dx, (t - arrival) * dy) for t in range(-3, 5)])
    # Translate both trajectories together so each object stays entirely in view.
    origin = []
    for axis, extent in enumerate(size):
        offsets = [point[axis] for path in paths for point in path]
        origin.append(rng.randint(radius + 6 - min(offsets), extent - radius - 7 - max(offsets)))
    return [[(origin[0] + x, origin[1] + y) for x, y in path] for path in paths]


def layouts(trials, seed):
    rng = Random(seed)
    for size in trials.SIZES:
        pairs = list(permutations(trials.COLORS, 2))
        rng.shuffle(pairs)
        for index, (target, forbidden) in enumerate(pairs):
            case_seed = rng.getrandbits(63)
            local = Random(case_seed)
            meet = (2, 4)[index % 2]
            # Both tracks and radii span at most 11.72 radii along one axis.
            # Reserve another 20 pixels for margins and integer step rounding.
            limit = (min(size) - 20) // 12
            large = min(limit, local.randint(21, 25) + size[0] // 120)
            primary, hazard = crossing(local, size, large, meet)
            for _ in range(100):
                small, clear = trials.trajectory(local, size, local.uniform(1.3, 2.3))
                if all(dist(a, b) > 2 * large + small + 12 for a in clear for b in primary + hazard):
                    break
            else:
                raise RuntimeError("Failed to fit the independent track")
            yield dict(seed=case_seed, size=size, target=target, forbidden=forbidden, meet=meet,
                       large=large, primary=primary, hazard=hazard, small=small, clear=clear)


def render(case, colors, frame, *, blocked=False, absent=False):
    image = Image.new("RGB", case["size"], "#202835")
    draw = ImageDraw.Draw(image)

    def disc(name, radius, color):
        x, y = case[name][frame]
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=colors[color])

    if not absent:
        disc("primary", case["large"], case["target"])
        if not blocked:
            disc("clear", case["small"], case["target"])
    disc("hazard", case["large"], case["forbidden"])
    data = BytesIO()
    image.save(data, "JPEG", quality=86)
    return data.getvalue()


def decide(channel, case, images, mode):
    info = dict(width=case["size"][0], height=case["size"][1], description=case["description"],
                controls=case["controls"], fps=20, grid_frames=4, remaining_s=29.8,
                watchdog_frames=200, max_keys=8, max_steps=200)
    frames = [(i / 20, image) for i, image in enumerate(images, 1)]
    held = dict(keys=["a"] if mode == "held_key" else [],
                buttons=["left"] if mode == "held_button" else [], pointer=None)
    channel.send(dict(frame=4, elapsed_s=.2, frames=frames, image=images[-1], info=info, held=held,
                      program_left_s=.1 if mode == "active_program" else 0, last_action={}))
    if not channel.poll(90):
        raise TimeoutError("No participant response")
    answer = channel.recv()
    answer["images"] = [sha256(image).hexdigest() for image in images]
    if answer["tool"] == "click":
        p = answer["params"]
        point = p["x"], p["y"]
        answer["forbidden"] = dist(point, case["hazard"][-1]) <= case["large"]
        answer["crossed"] = any(dist(point, q) <= case["large"] for q in case["hazard"][3:])
        # A point occupied two frames ahead can become a physical hit two frames
        # later. Count that hit at the fixed delay and report its earlier risk.
        on_primary = dist(point, case["primary"][-1]) <= case["large"]
        on_alternative = dist(point, case["clear"][-1]) <= case["small"]
        answer["effect_hit"] = (mode == "open" and p.get("button", "left") == "left"
                                and answer["ns"] < 200_000_000 and not answer["forbidden"]
                                and (on_primary or on_alternative))
        answer["hit"] = answer["effect_hit"] and not answer["crossed"]
    return answer


def measure(channel, trials, instructions, seed):
    for index, case in enumerate(layouts(trials, seed)):
        positive = f"Hit the {case['target']} targets."
        case["description"], case["controls"] = instructions(
            index, positive, case["forbidden"], trials.CONTROLS, False)
        images = [render(case, trials.COLORS, t) for t in range(4)]
        blocked = [render(case, trials.COLORS, t, blocked=True) for t in range(4)]
        mode = BUSY[index // 2 % len(BUSY)]
        case["open"] = decide(channel, case, images, "open")
        case["blocked"] = decide(channel, case, blocked, "blocked")
        if mode == "absent":
            images = [render(case, trials.COLORS, t, absent=True) for t in range(4)]
        case["control"] = mode
        case["withheld"] = decide(channel, case, images, mode)
        yield case


def summarize(rows):
    if len(rows) != 168 or len({(tuple(r["size"]), r["target"], r["forbidden"]) for r in rows}) != 168:
        raise ValueError("Incomplete target draw")
    shots = [r["open"] for r in rows]
    controls = [r[key] for r in rows for key in ("blocked", "withheld")]
    replies = shots + controls
    times = sorted(r["ns"] for r in shots)
    hits = sum(r.get("hit", False) for r in shots)
    effects = sum(r.get("effect_hit", False) for r in shots)
    clicks = sum(r["tool"] == "click" for r in shots)
    forbidden = sum(r.get("forbidden", False) for r in replies)
    crossed = sum(r.get("crossed", False) for r in replies)
    late = sum(r["ns"] >= 200_000_000 for r in replies)
    failed = sum(r["tool"] != "skip" for r in controls)
    errors = sum(r["tool"] not in ("click", "skip") or r["params"].get("button", "left") != "left"
                 for r in replies)
    latency = {str(p): times[ceil(len(times)*p/100)-1] / 1e6 for p in (50, 95, 99, 100)}
    by_frame = Counter(row["meet"] for row in rows if row["open"].get("hit"))
    return dict(windows=len(rows), decisions=len(replies), clicks=clicks, hits=hits,
                effect_frame_hits=effects, hits_by_meeting_frame={str(t): by_frame[t] for t in (2, 4)},
                missed_clicks=clicks-effects, abstentions=sum(r["tool"] == "skip" for r in shots),
                controls=len(controls), extra_controls=Counter(row["control"] for row in rows),
                failed_controls=failed, forbidden_hits=forbidden, occupied_during_delay=crossed,
                open_crossings=sum(r.get("crossed", False) for r in shots),
                late=late, unexpected=errors, latency_ms=latency,
                passed=hits >= 160 and latency["95"] < 100 and not (crossed or failed or errors or late))


def run(args):
    bench = args.benchmarks.resolve()
    for name, digest in SOURCES.items():
        if sha256((bench / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed dependency {name}")
    sys.path[:0] = [str(bench / folder) for folder in ("directed-drags", "unfamiliar-game-coverage")]
    import target_trials

    frozen = run_path(str(bench / "directed-drags/transfer.py"))["frozen"]
    rules = run_path(str(bench / "target-exclusions/trials.py"))["instructions"]
    cells = run_path(str(bench / "submission-output/compact-policy-sources/notebook_imports.py"))["python_cells"]
    data = (args.build / "sdcp-contest.ipynb").read_bytes()
    notebook = sha256(data).hexdigest()
    for name, body in cells(json.loads(data)):
        if (args.build / "modules" / name).read_bytes() != body:
            raise ValueError(f"Staged source differs from notebook: {name}")
    with frozen(args.build, args.kit, notebook) as channel:
        rows = list(measure(channel, target_trials, rules, args.seed))
    return dict(seed=args.seed, notebook=notebook, referee=target_trials.digest(Path(__file__)),
                dependencies=SOURCES, sdk=target_trials.digest(args.kit / "gga/protocol.py"),
                python=sys.version.split()[0], pillow=pillow_version, fps=20, delay=4,
                summary=summarize(rows), windows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seed", type=int, required=True)
    args = cli.parse_args()
    result = run(args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        print(json.dumps(result, separators=(",", ":")), file=out)
    print(json.dumps(result["summary"]))
