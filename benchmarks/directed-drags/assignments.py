"""Static drag assignments. Only SDK observations cross into the player process."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from math import dist
from multiprocessing import get_context
from pathlib import Path
import sys

from PIL import Image, ImageDraw, __version__ as pillow_version

siblings = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(siblings / name) for name in ("kaggle_coverage", "unfamiliar-game-coverage")]
from target_trials import COLORS, FPS, GRID, digest, participant


CONTROL = "fc1ad2a73c39245754a0a3fb077f8af9857a918a3a76c5971fedf20bc90e0cec"
SIZES = ((480, 320), (960, 540), (320, 480), (540, 960))
PAIRS = (("puck", "goal"), ("crate", "bin"), ("gem", "socket"), ("plug", "port"), ("token", "tile"))
RADIUS = 18


def board(size, mirror):
    width, height = size
    points = [(width // 4, height // 3), (3 * width // 4, 2 * height // 3)]
    if mirror:
        points.reverse()
    image = Image.new("RGB", size, "#202835")
    draw = ImageDraw.Draw(image)
    for color, (x, y) in zip(("red", "blue", "yellow"), [*points, (width // 2, height // 4)]):
        shape = draw.rectangle if color == "blue" else draw.ellipse
        shape((x-RADIUS, y-RADIUS, x+RADIUS, y+RADIUS), fill=COLORS[color])
    buf = BytesIO()
    image.save(buf, format="JPEG", quality=86)
    return buf.getvalue(), points


def trajectory(params, start):
    """Use just the SDK's pure step expansion and frame scheduler, with no host."""
    from gga.inputs import Inputs, schedule
    steps = Inputs(None).steps("drag", params)
    starts, end, _ = schedule(steps, start, set(), set())
    return [dict(keys=[], buttons=step["buttons"], x=step.get("x"), y=step.get("y"),
                 start_frame=first, end_frame=last)
            for step, first, last in zip(steps, starts, starts[1:] + [end + 200])]


def play(channel, size, jpeg, description, controls):
    info = dict(width=size[0], height=size[1], description=description, controls=controls,
                fps=FPS, grid_frames=GRID, watchdog_frames=200, max_keys=8, max_steps=200)
    program, receipt, replies = [], {}, []
    for frame in range(GRID, 11 * GRID, GRID):
        active = [step for step in program if step["end_frame"] > frame]
        pointer, buttons, remaining = None, [], 0
        if active:
            current = active[0] if active[0]["buttons"] else program[-2]
            pointer = [current["x"], current["y"]]
            buttons = active[0]["buttons"]
            remaining = max(0, active[-1]["start_frame"] - frame)
        frames = [(i / FPS, jpeg) for i in range(frame - GRID + 1, frame + 1)]
        channel.send(dict(frame=frame, elapsed_s=frame / FPS, image=jpeg, frames=frames,
                          info=dict(**info, remaining_s=30 - frame / FPS), last_action=receipt,
                          held=dict(keys=[], buttons=buttons, pointer=pointer),
                          program=active, program_left_s=remaining / FPS))
        if not channel.poll(90):
            raise TimeoutError("No assignment response")
        reply = channel.recv()
        replies.append(dict(**reply, frame=frame, held=buttons, remaining_frames=remaining))
        elapsed = reply["ns"] / 1e9
        receipt = dict(tool=reply["tool"], ok="error" not in reply, error=reply.get("error"),
                       frame=frame + GRID, run_frame=frame, wall_latency_s=elapsed,
                       received_frame=frame + int(elapsed * FPS))
        if reply["tool"] == "drag":
            program = trajectory(reply["params"], frame + GRID)
    return replies


def assignments(channel):
    for size, mirror in product(SIZES, (False, True)):
        jpeg, (source, target) = board(size, mirror)
        def inside_target(point):
            return all(abs(a - b) <= RADIUS for a, b in zip(point, target))

        # Restart the same player on identical pixels to expose stale attempt state.
        for obj, goal in PAIRS:
            for description, controls in (
                (f"Drag the red {obj} onto the blue {goal}.", "Mouse"),
                (f"Move the red {obj} into the blue {goal}.", "Drag and drop with the mouse."),
                (f"Press and hold the red {obj}, then release over the blue {goal}.", "Mouse"),
            ):
                replies = play(channel, size, jpeg, description, controls)
                first = next((r for r in replies if r["tool"] == "drag"), None)
                correct = reversed_drag = False
                if first:
                    p = first["params"]
                    start, end = (p["x"], p["y"]), (p["x2"], p["y2"])
                    correct = (p.get("button", "left") == "left" and dist(start, source) <= RADIUS
                               and inside_target(end))
                    reversed_drag = inside_target(start) and dist(end, source) <= RADIUS
                yield dict(size=size, source=source, target=target, jpeg=sha256(jpeg).hexdigest(),
                           description=description, controls=controls, replies=replies,
                           correct=correct, reversed=reversed_drag)


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    modules = args.build.resolve() / "modules"
    receipt = json.loads((args.build / "build.json").read_bytes())
    if digest(args.build / "sdcp-contest.ipynb") != receipt["notebook"]:
        raise ValueError("Notebook digest mismatch")
    if {p.name: digest(p) for p in modules.glob("*.py")} != receipt["files"]:
        raise ValueError("Module digest mismatch")
    sys.path.insert(0, str(args.kit.resolve()))
    ctx = get_context("spawn")
    channel, remote = ctx.Pipe()
    worker = ctx.Process(target=participant, args=(remote, modules, args.kit.resolve()))
    worker.start()
    remote.close()
    try:
        episodes = list(assignments(channel))
        channel.send(None)
    finally:
        channel.close()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.terminate()
            worker.join()
    if worker.exitcode:
        raise RuntimeError("Participant failed")
    replies = [r for episode in episodes for r in episode["replies"]]
    counts = Counter(r["tool"] for r in replies)
    hits = sum(e["correct"] for e in episodes)
    reversals = sum(e["reversed"] for e in episodes)
    held = [r for r in replies if r["held"]]
    late = sum(r["ns"] * FPS >= GRID * 1e9 for r in replies)
    passed = (counts["skip"] == 1200 if receipt["notebook"] == CONTROL
              else hits >= 114 and not reversals and hits == counts["drag"]
              and hits + counts["skip"] == 1200 and all(r["tool"] == "skip" for r in held))
    summary = dict(episodes=len(episodes), decisions=len(replies), tools=counts,
                   correct=hits, reversed=reversals, held=len(held), late=late, passed=passed)
    report = dict(notebook=receipt["notebook"], referee=digest(Path(__file__)), fps=FPS,
                  grid=GRID, python=sys.version.split()[0], pillow=pillow_version,
                  sdk={name: digest(args.kit / "gga" / name) for name in ("protocol.py", "inputs.py", "lockstep.py")},
                  summary=summary, episodes=episodes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(json.dumps(summary))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
