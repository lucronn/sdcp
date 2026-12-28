"""Paired JPEG trials for documented openings, moving targets and directed drops."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
from itertools import permutations
import json
from math import ceil, dist
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version


PARENT = "eba4cb099b2a1ea799c1dcadd7e5bb0d85afdc02ffa4ce3ec7f5f5e87bd933f8"
FPS, GRID = 20, 4
OPENINGS = ("Space", "Enter", "triangle")


def title(rng, size, opening):
    width, height = size
    scale = min(size)
    x = rng.randint(round(.35 * width), round(.65 * width))
    y = rng.randint(round(.35 * height), round(.65 * height))
    image = Image.new("RGB", size, "#9caebe")
    draw = ImageDraw.Draw(image)
    triangle = None
    if opening == "triangle":
        radius = round(.17 * scale)
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill="#16243d")
        half = round(.085 * scale)
        triangle = [(x-half, y-half), (x+half, y), (x-half, y+half)]
        draw.polygon(triangle, fill="white")
        clause = "Click to start."
    else:
        clause = f"Press {opening} to start."
        font = ImageFont.load_default(size=round(.06 * scale))
        draw.text((width // 2, y), clause, anchor="mm", font=font, fill="#16243d")
    buf = BytesIO()
    image.save(buf, format="JPEG", quality=86)
    return clause, triangle, buf.getvalue()


def correct_start(reply, case):
    params = reply["params"]
    if case["opening"] != "triangle":
        return reply["tool"] == "press_key" and params["key"] == case["opening"]
    if reply["tool"] != "click" or params.get("button", "left") != "left":
        return False
    (left, _), (right, cy), _ = case["triangle"]
    return left <= params["x"] and 2 * abs(params["y"] - cy) <= right - params["x"]


def layouts(rng, targets, drags):
    """Draw all ordered color pairs and two independent tracks per size and color."""
    from gga.inputs import drag_moves

    tracks = [(size, color) for size in targets.SIZES for color in targets.COLORS] * 2
    pairs = list(permutations(drags.COLORS, 2))
    rng.shuffle(tracks)
    rng.shuffle(pairs)
    for family, cases in (("target", tracks), ("drag", pairs)):
        for i, (a, b) in enumerate(cases):
            opening = OPENINGS[i % len(OPENINGS)]
            # Balance each opening across 0 to 1 s of additional title time.
            delay = GRID * ((i // len(OPENINGS)) % 6)
            if family == "target":
                size, color = a, b
                sprites = targets.scene(rng, size, color, rng.uniform(1.35, 2.25))
                radius, track = sprites[color]
                description = f"Click the {color} targets."
                controls = targets.CONTROLS
                # The target expires at the next grid point, as in target_trials.
                frames = [targets.render(sprites, size, color, t, visible=t < 7) for t in range(8)]
                packets = [frames[:GRID], frames[GRID:], [frames[-1]] * GRID]
                details = dict(color=color, radius=radius, track=track)
            else:
                source, target = a, b
                size, sprites, jpeg = drags.scene(rng, source, target)
                item, receiver = rng.choice(drags.OBJECTS)
                description = f"Drag the {source} {item} into the {target} {receiver}."
                controls = drags.CONTROLS
                moves = drag_moves(sprites[0]["x"], sprites[0]["y"], sprites[1]["x"], sprites[1]["y"])
                # Keep the same board until after release to expose duplicates.
                packets = [[jpeg] * GRID] * (5 + ceil(moves / GRID))
                details = dict(sprites=sprites)
            clause, triangle, menu = title(rng, size, opening)
            case = dict(family=family, size=size, opening=opening, delay_frames=delay,
                        triangle=triangle, controls=f"{clause} {controls}", description=description,
                        title_sha256=sha256(menu).hexdigest(), play_grids=len(packets),
                        play_sha256=[sha256(data).hexdigest() for data in dict.fromkeys(
                            jpeg for packet in packets for jpeg in packet)], **details)
            yield case, menu, packets


def expand(reply, frame, pointer):
    """Use the kit's pure step expansion and scheduler for a released controller."""
    from gga.inputs import Inputs, schedule
    from gga.protocol import max_hold_frames

    steps = Inputs(None).steps(reply["tool"], reply["params"])
    starts, end, _ = schedule(steps, frame, set(), set(), tuple(pointer) if pointer else None)
    return [dict(keys=step["keys"], buttons=step["buttons"], x=step.get("x"), y=step.get("y"),
                 start_frame=first, end_frame=last)
            for step, first, last in zip(steps, starts, starts[1:] + [end + max_hold_frames()])]


def play(channel, case, menu, packets, drags):
    """Apply each reply on the next grid and keep checking through release."""
    from gga.protocol import max_hold_frames

    width, height = case["size"]
    brief = dict(width=width, height=height, controls=case["controls"], description=case["description"],
                 fps=FPS, grid_frames=GRID, watchdog_frames=max_hold_frames(), max_keys=8, max_steps=200)
    program, receipt, replies = [], {}, []
    pointer = None
    first_play = None
    gesture = None
    released = False
    correct = False
    issue = None
    frame = GRID
    while True:
        if first_play is None and frame > FPS * 2:
            issue = "no_start"
            break
        playing = first_play is not None and frame >= first_play
        if playing:
            index = (frame - first_play) // GRID
            if index == len(packets):
                break
            images = packets[index]
        else:
            images = [menu] * GRID

        active = [s for s in program if s["end_frame"] > frame]
        for step in program:
            if step["start_frame"] <= frame and step["x"] is not None:
                pointer = [step["x"], step["y"]]
        keys = active[0]["keys"] if active else []
        buttons = active[0]["buttons"] if active else []
        left = max(0, active[-1]["start_frame"] - frame) if active else 0
        held = dict(keys=keys, buttons=buttons, pointer=pointer)
        if gesture and not released and not (buttons or left):
            released = True
            if case["family"] == "drag":
                correct = (correct and drags.inside(case["sprites"][1], *pointer))

        channel.send(dict(frame=frame, elapsed_s=frame / FPS, image=images[-1],
                          info=dict(**brief, remaining_s=30 - frame / FPS), last_action=receipt,
                          frames=[((frame - GRID + i + 1) / FPS, jpeg) for i, jpeg in enumerate(images)],
                          held=held, program=active, program_left_s=left / FPS))
        if not channel.poll(90):
            raise TimeoutError("No participant response")
        reply = channel.recv()
        tool, params = reply["tool"], reply["params"]
        replies.append(dict(**reply, frame=frame, held=held, remaining_frames=left))
        latency = reply["ns"] / 1e9
        received = frame + int(latency * FPS)
        if tool == "error" or received >= frame + GRID:
            issue = "error" if tool == "error" else "late"
            break
        receipt = dict(tool=tool, ok=True, error=None, frame=frame + GRID, run_frame=frame,
                       received_frame=received, wall_latency_s=round(latency, 3))
        frame += GRID
        if tool == "skip":
            continue
        if keys or buttons or left:
            issue = "replaced_input"
            break
        if not playing:
            if not correct_start(reply, case):
                issue = "wrong_opening"
                break
            if first_play is None:
                first_play = frame + case["delay_frames"] + GRID
        elif case["family"] == "target":
            if tool != "click" or index != 0:
                issue = "stale" if tool == "click" else "unexpected"
                break
            gesture = frame
            correct = (params.get("button", "left") == "left"
                       and dist((params["x"], params["y"]), case["track"][-1]) <= case["radius"])
        else:
            if tool != "drag" or gesture:
                issue = "duplicate" if tool == "drag" else "unexpected"
                break
            gesture = frame
            correct = (params.get("button", "left") == "left"
                       and drags.inside(case["sprites"][0], params["x"], params["y"]))
        program = expand(reply, frame, pointer)
    if not issue and gesture:
        if not released:
            issue = "unfinished"
        elif not correct:
            issue = "wrong_drop" if case["family"] == "drag" else "miss"
    return dict(first_play=first_play, gesture_frame=gesture, released=released,
                result=issue or ("hit" if gesture else "abstained"), replies=replies)


def summarize(rows):
    results = Counter(row["result"] for row in rows)
    replies = [reply for row in rows for reply in row["replies"]]
    held = [r for r in replies if r["held"]["buttons"] or r["held"]["keys"] or r["remaining_frames"]]
    success = results["hit"] / len(rows)
    passed = (len(rows) >= 48 and success >= .95 and not results.keys() - {"hit", "abstained", "miss"}
              and all(r["tool"] == "skip" for r in held))
    return dict(cases=len(rows), decisions=len(replies), results=results, success_rate=success,
                held=len(held), replaced=sum(r["tool"] != "skip" for r in held),
                released=sum(r["released"] for r in rows), passed=passed)


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "trial", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seed", type=int, required=True)
    args = cli.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    bench = args.benchmarks.resolve()
    sys.path[:0] = [str(args.kit.resolve()), str(bench / "unfamiliar-game-coverage"),
                    str(bench / "directed-drags")]
    import target_trials

    spec = spec_from_file_location("drag_layouts", bench / "directed-drags/transfer.py")
    drags = module_from_spec(spec)
    spec.loader.exec_module(drags)
    digest = target_trials.digest
    trial = json.loads((args.trial / "build.json").read_bytes())
    if trial["parent"] != PARENT:
        raise ValueError("Unexpected predecessor")
    episodes = []
    with drags.frozen(args.parent, args.kit, PARENT) as parent, \
            drags.frozen(args.trial, args.kit, trial["notebook"]) as candidate:
        for case, menu, packets in layouts(Random(args.seed), target_trials, drags):
            case["parent"] = play(parent, case, menu, packets, drags)
            case["trial"] = play(candidate, case, menu, packets, drags)
            episodes.append(case)
    summary = {side: {family: summarize([e[side] for e in episodes if e["family"] == family])
                      for family in ("target", "drag")} for side in ("parent", "trial")}
    passed = all(row["passed"] for row in summary["trial"].values())
    report = dict(parent=PARENT, trial=trial["notebook"], seed=args.seed, fps=FPS, grid=GRID,
                  referee=digest(Path(__file__)), python=sys.version.split()[0], pillow=pillow_version,
                  helpers={m.__name__: digest(Path(m.__file__)) for m in (target_trials, drags, drags.assignments)},
                  sdk={n: digest(args.kit / "gga" / n) for n in ("protocol.py", "inputs.py", "lockstep.py")},
                  summary=summary, passed=passed, episodes=episodes)
    with args.output.open("x") as output:
        print(json.dumps(report, separators=(",", ":")), file=output)
    print(json.dumps(summary, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
