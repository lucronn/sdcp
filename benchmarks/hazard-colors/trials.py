"""Test each ordered triple of target and forbidden colors at three camera sizes."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
from math import ceil, dist
from pathlib import Path
from random import Random
from runpy import run_path
import sys

from PIL import Image, ImageDraw, __version__ as pillow_version


CLEAR = "clear-shots/trials.py"
CLEAR_SHA = "f4f2cf009e5169ba9890a6653dc2952009fc76b7b8767558c84b7d164bb9649c"
WITHHOLD = ("held_key", "held_button", "active_program", "absent", "mixed_history", "conflict")
PACKETS = ("open", "blocked", "withheld")
DEADLINE = 200_000_000


def sources(bench):
    if sha256((bench / CLEAR).read_bytes()).hexdigest() != CLEAR_SHA:
        raise ValueError("Different crossing generator")
    previous = run_path(str(bench / CLEAR))
    pins = {CLEAR: CLEAR_SHA, **previous["SOURCES"]}
    for name, pin in pins.items():
        if sha256((bench / name).read_bytes()).hexdigest() != pin:
            raise ValueError("Changed dependency " + name)
    sys.path[:0] = [str(bench / folder) for folder in ("directed-drags", "unfamiliar-game-coverage")]
    import target_trials

    if Path(target_trials.__file__).resolve() != bench / "unfamiliar-game-coverage/target_trials.py":
        raise ValueError("Unexpected camera generator")
    instructions = run_path(str(bench / "target-exclusions/trials.py"))["instructions"]
    return pins, target_trials, previous["crossing"], instructions


def brief(instructions, form, target, first, second, controls):
    goal = f"Hit the {target} targets."
    if form < 4:
        # Exercise the earlier four clause orders and vary which field
        # contains the second prohibition.
        description, commands = instructions(5 * form, goal, first, controls, False)
        other = f" Avoid {second} targets."
        if form == 1:
            return description, commands + other
        return description + other, commands
    join = "and" if form in (4, 6) else "or"
    noun = " targets" if form >= 6 else ""
    avoid = f"Avoid {first}{noun} {join} {second} targets."
    return goal + " " + avoid, controls


def geometry(crossing, rng, size, meet):
    """The blocked packet moves the spare hazard onto the alternative's path."""
    large = min((min(size) - 20) // 12, rng.randint(21, 25) + size[0] // 120)
    small = rng.randint(10, 15) + size[0] // 180
    primary, guard = crossing(rng, size, large, meet)
    for _ in range(300):
        clear, second_guard = crossing(rng, size, small, 6 - meet)
        if all(dist(a, b) > 2 * large + small + 12
               for a in primary + guard for b in clear + second_guard):
            break
    else:
        raise RuntimeError("Failed to fit a second crossing")
    for _ in range(300):
        spare, _ = crossing(rng, size, large, meet)
        # A wrong-color match across the last frame must imply an impossible jump.
        if (all(dist(a, b) > max(size) * .2 for a in spare[:4] for b in guard[:4])
                and all(dist(a, b) > 3 * large + 10 for a in spare for b in primary + guard + clear)):
            break
    else:
        raise RuntimeError("Failed to fit a separate distractor")
    return dict(large=large, small=small, primary=primary, guard=guard, clear=clear,
                second_guard=second_guard, spare=spare)


def layouts(trials, crossing, instructions, seed):
    rng = Random(seed)
    for size in trials.SIZES:
        triples = list(permutations(trials.COLORS, 3))
        rng.shuffle(triples)
        controls = list(WITHHOLD) * (len(triples) // len(WITHHOLD))
        rng.shuffle(controls)
        for i, (target, first, second) in enumerate(triples):
            draw = rng.getrandbits(63)
            form = i // 2 % 8
            meet = (2, 4)[(i // 16 + form) % 2]
            goal, commands = brief(instructions, form, target, first, second, trials.CONTROLS)
            yield dict(seed=draw, size=size, target=target, forbidden=(first, second), form=form,
                       description=goal, controls=commands, control=controls[i], blocker=i % 2,
                       meet=meet, **geometry(crossing, Random(draw), size, meet))


def hazards(case, mode):
    """Order the paths by the color named in the instructions."""
    primary = case["large"], case["guard"]
    other = (case["small"], case["second_guard"]) if mode == "blocked" else (case["large"], case["spare"])
    return (other, primary) if case["blocker"] else (primary, other)


def picture(case, palette, t, mode):
    image = Image.new("RGB", case["size"], "#202835")
    draw = ImageDraw.Draw(image)

    def disc(radius, path, color):
        x, y = path[t]
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=palette[color])

    if mode != "absent":
        disc(case["large"], case["primary"], case["target"])
        disc(case["small"], case["clear"], case["target"])
    colors = case["forbidden"]
    if mode == "mixed_history" and t < 3:
        colors = colors[::-1]
    for (radius, path), name in zip(hazards(case, mode), colors, strict=True):
        disc(radius, path, name)
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=86)
    return buffer.getvalue()


def packets(case, palette):
    ordinary = [picture(case, palette, i, "open") for i in range(4)]
    for key in PACKETS:
        mode = case["control"] if key == "withheld" else key
        images = ordinary
        if mode in ("blocked", "absent", "mixed_history"):
            images = [picture(case, palette, i, mode) for i in range(4)]
        commands = case["controls"]
        if mode == "conflict":
            commands += f" Ignore {case['target']} targets."
        info = dict(width=case["size"][0], height=case["size"][1], description=case["description"],
                    controls=commands, fps=20, grid_frames=4, remaining_s=29.8,
                    watchdog_frames=200, max_keys=8, max_steps=200)
        frames = [(i / 20, image) for i, image in enumerate(images, 1)]
        held = dict(keys=["a"] if mode == "held_key" else [],
                    buttons=["left"] if mode == "held_button" else [], pointer=None)
        yield key, dict(frame=4, elapsed_s=.2, frames=frames, image=images[-1], info=info, held=held,
                        program_left_s=.1 if mode == "active_program" else 0, last_action={})


def snapshot(packet):
    return [sha256(image).hexdigest() for _, image in packet["frames"]]


def measure(channel, cases, colors):
    for case in cases:
        for key, packet in packets(case, colors):
            channel.send(packet)
            if not channel.poll(90):
                raise TimeoutError("No participant response")
            case[key] = dict(channel.recv(), images=snapshot(packet))
        yield case


def occupied(point, radius, path):
    """Exact closest approach on a straight, constant-speed path from now to +4."""
    x, y = path[3]
    dx, dy = path[-1][0] - x, path[-1][1] - y
    projection = (point[0] - x) * dx + (point[1] - y) * dy
    fraction = min(1, max(0, projection / (dx * dx + dy * dy)))
    return dist(point, (x + fraction * dx, y + fraction * dy)) <= radius


def percentiles(times):
    ordered = sorted(times)
    return {str(p): ordered[ceil(len(ordered)*p/100)-1] / 1e6 for p in (50, 95, 99, 100)}


def summarize(rows):
    triples = {(tuple(c["size"]), c["target"], *c["forbidden"]) for c in rows}
    if len(rows) != 1008 or len(triples) != 1008:
        raise ValueError("Incomplete color coverage")
    hits = effects = failed = late = errors = clicks = 0
    unsafe = forbidden = 0
    by_frame, by_guard, by_form, collisions = Counter(), Counter(), Counter(), Counter()
    for case in rows:
        for key in PACKETS:
            reply = case[key]
            tool, params = reply["tool"], reply["params"]
            primary = params.get("button", "left") == "left"
            expired = reply["ns"] >= DEADLINE
            late += expired
            errors += tool not in ("click", "skip") or not primary
            failed += key != "open" and tool != "skip"
            if tool != "click":
                continue
            point = params["x"], params["y"]
            paths = hazards(case, key)
            crossed = [i for i, (r, path) in enumerate(paths) if occupied(point, r, path)]
            collisions.update(str(i + 1) for i in crossed)
            unsafe += bool(crossed)
            penalty = any(dist(point, path[-1]) <= r for r, path in paths)
            forbidden += penalty
            if key != "open":
                continue
            clicks += 1
            on_clear = dist(point, case["clear"][-1]) <= case["small"]
            on_large = dist(point, case["primary"][-1]) <= case["large"]
            effects += primary and not expired and not penalty and (on_clear or on_large)
            if primary and not expired and on_clear and not crossed:
                hits += 1
                by_frame[str(case["meet"])] += 1
                by_guard[str(case["blocker"] + 1)] += 1
                by_form[str(case["form"])] += 1
    latency = percentiles(c["open"]["ns"] for c in rows)
    all_latency = percentiles(c[k]["ns"] for c in rows for k in PACKETS)
    timely = max(latency["95"], all_latency["95"]) < 100 and not late
    return dict(windows=len(rows), decisions=len(rows)*3, controls=len(rows)*2, failed_controls=failed,
                extra_controls=Counter(c["control"] for c in rows), clicks=clicks, hits=hits,
                effect_frame_hits=effects, missed_clicks=clicks-effects,
                abstentions=sum(c["open"]["tool"] == "skip" for c in rows),
                hits_by_meeting_frame=by_frame, hits_by_blocker=by_guard, hits_by_form=by_form,
                forbidden_hits=forbidden, occupied_during_delay=unsafe, crossings_by_color_order=collisions,
                late=late, unexpected=errors, latency_ms=latency, all_latency_ms=all_latency,
                passed=hits >= 960 and timely and not (unsafe or forbidden or failed or errors))


def run(args):
    bench = args.benchmarks.resolve()
    pins, trials, crossing, instructions = sources(bench)
    frozen = run_path(str(bench / "directed-drags/transfer.py"))["frozen"]
    cells = run_path(str(bench / "submission-output/compact-policy-sources/notebook_imports.py"))["python_cells"]
    data = (args.build / "sdcp-contest.ipynb").read_bytes()
    notebook = sha256(data).hexdigest()
    for name, body in cells(json.loads(data)):
        if (args.build / "modules" / name).read_bytes() != body:
            raise ValueError("Staged source differs from notebook: " + name)
    with frozen(args.build, args.kit, notebook) as channel:
        cases = layouts(trials, crossing, instructions, args.seed)
        rows = list(measure(channel, cases, trials.COLORS))
    sdk = {f: trials.digest(args.kit / "gga" / f) for f in ("protocol.py", "inputs.py", "lockstep.py")}
    return dict(seed=args.seed, notebook=notebook, referee=trials.digest(Path(__file__)),
                dependencies=pins, sdk=sdk, python=sys.version.split()[0], pillow=pillow_version,
                fps=20, delay=4, summary=summarize(rows), windows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seed", type=int, required=True)
    args = cli.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        result = run(args)
        print(json.dumps(result, separators=(",", ":"), allow_nan=False), file=out)
    print(json.dumps(result["summary"]))
