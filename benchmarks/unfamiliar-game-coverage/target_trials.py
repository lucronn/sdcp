"""Offline point-and-click trial. Only SDK observations cross into the participant process."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import ceil, cos, dist, pi, sin
from multiprocessing import get_context
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns

from PIL import Image, ImageDraw, __version__ as pillow_version


FPS, GRID = 20, 4
SIZES = ((480, 320), (720, 480), (960, 540))
COLORS = {
    "red": "#e63535", "green": "#25ce53", "blue": "#2558ee", "yellow": "#ffdb29",
    "orange": "#f58924", "purple": "#9f43e5", "cyan": "#20d6df", "pink": "#ef499c",
}
CONTROLS = "Left click to shoot."
WINDOWS = 6


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def participant(channel, modules, kit):
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    player = Agent()
    while (packet := channel.recv()) is not None:
        obs = Observation(**packet)
        size = obs.info["width"], obs.info["height"]
        catalog = tools(*size)
        start = perf_counter_ns()
        try:
            answer = player.step(obs, catalog)
            ns = perf_counter_ns() - start
            params = validate(answer.tool, answer.params, *size)
            channel.send(dict(tool=answer.tool, params=params, ns=ns))
        except Exception as exc:
            channel.send(dict(tool="error", params={}, ns=perf_counter_ns() - start,
                              error=type(exc).__name__))


def trajectory(rng, size, travel):
    radius = rng.randint(9, 16) + size[0] // 180
    angle = rng.uniform(0, 2 * pi)
    margin = ceil(radius * (1 + travel)) + 4
    x, y = (rng.randint(margin, length - margin) for length in size)
    dx, dy = cos(angle) * radius * travel, sin(angle) * radius * travel
    centers = [(round(x + t * dx / GRID), round(y + t * dy / GRID)) for t in range(-3, 5)]
    return radius, centers


def scene(rng, size, target, travel):
    """Reserve unobstructed tracks for all objects over the entire decision window."""
    sprites = {}
    others = rng.sample([name for name in COLORS if name != target], rng.randint(2, 5))
    for name in [target, *others]:
        for _ in range(100):
            radius, path = trajectory(rng, size, travel if name == target else rng.uniform(.4, 2.2))
            if all(dist(a, b) > radius + r + 6 for r, other in sprites.values()
                   for a, b in zip(path, other)):
                sprites[name] = radius, path
                break
        else:
            raise RuntimeError("Failed to place non-overlapping objects")
    return sprites


def render(sprites, size, target, frame, *, visible=True):
    image = Image.new("RGB", size, "#202835")
    draw = ImageDraw.Draw(image)
    for name, (r, track) in sprites.items():
        if name == target and not visible:
            continue
        x, y = track[frame]
        draw.ellipse((x-r, y-r, x+r, y+r), fill=COLORS[name])
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=86)
    return buffer.getvalue()


def decide(channel, size, brief, controls, number, images, previous=None):
    info = dict(width=size[0], height=size[1], description=brief, controls=controls,
                remaining_s=(WINDOWS * 8 + 4 - number) / FPS, fps=FPS, grid_frames=GRID,
                watchdog_frames=200, max_keys=8, max_steps=200)
    frames = [((number - len(images) + i + 1) / FPS, jpeg) for i, jpeg in enumerate(images)]
    pointer, receipt = None, {}
    if previous:
        pointer = previous["pointer"]
        receipt = previous["receipt"]
    channel.send(dict(frame=number, elapsed_s=number / FPS, info=info, frames=frames,
                      image=images[-1], held=dict(keys=[], buttons=[], pointer=pointer),
                      last_action=receipt))
    if not channel.poll(90):
        raise TimeoutError("Participant decision exceeded 90 s")
    result = channel.recv()
    if result["tool"] == "click":
        params = result["params"]
        pointer = [params["x"], params["y"]]
    # This fixture fixes the four-frame delay and separately flags replies that
    # could miss that deadline if the handout occurred on the observation frame.
    elapsed = result["ns"] / 1e9
    received = number + int(elapsed * FPS)
    receipt = dict(tool=result["tool"], ok="error" not in result, error=result.get("error"),
                   frame=number + GRID, received_frame=received, run_frame=number, wall_latency_s=elapsed)
    return dict(**result, frame=number, receipt=receipt, late=received >= number + GRID,
                pointer=pointer, images=[sha256(data).hexdigest() for data in images])


def episode(channel, seed, size, color, verb):
    rng = Random(seed)
    brief = f"{verb} the {color} targets."
    previous = None
    records = []
    for i in range(WINDOWS):
        travel = rng.uniform(.5, .85) if i % 3 == 0 else rng.uniform(1.25, 2.4)
        sprites = scene(rng, size, color, travel)
        radius, track = sprites[color]
        frame = 8 * i + GRID
        images = [render(sprites, size, color, t) for t in range(GRID)]
        shot = decide(channel, size, brief, CONTROLS, frame, images, previous)
        # Score on the eighth frame, directly before expiry. Clear the target
        # whether the shot hit or missed so every build receives identical pixels.
        hit = (shot["tool"] == "click" and shot["params"].get("button", "left") == "left"
               and not shot["late"] and dist(shot["pointer"], track[-1]) <= radius)
        after = [render(sprites, size, color, t, visible=t < 7) for t in range(4, 8)]
        previous = decide(channel, size, brief, CONTROLS, frame + GRID, after, shot)
        records.append(dict(radius=radius, center=track[3], effect_center=track[-1],
                            current_hit=dist(track[3], track[-1]) <= radius,
                            hit=hit, shot=shot, expired=previous))
    return dict(seed=seed, size=size, brief=brief, windows=records)


def exclusions(channel, seed):
    size = SIZES[1]
    sprites = scene(Random(seed), size, "red", 1.6)
    pictures = [render(sprites, size, "red", t) for t in range(GRID)]
    absent = [render(sprites, size, "red", t, visible=False) for t in range(GRID)]
    brief = "Click the red targets."
    cases = {
        "missing_color": (brief, CONTROLS, absent),
        "disappeared": (brief, CONTROLS, pictures[:-1] + absent[-1:]),
        "forbidden": ("Do not click the red targets.", CONTROLS, pictures),
        "conflicting": (brief, "Left click to shoot. Never shoot red targets.", pictures),
        "ambiguous": ("Click the red targets. Click the blue targets.", CONTROLS, pictures),
        "secondary": (brief, "Use the right mouse button only.", pictures),
        "drag": (brief, "Drag each target to the box.", pictures),
        "sequence": ("Click the red targets in order.", CONTROLS, pictures),
        "unreadable": (brief, CONTROLS, pictures[:-1] + [b""]),
        "reset_single_frame": (brief, CONTROLS, pictures[-1:]),
    }
    return {name: decide(channel, size, goal, controls, GRID, images)
            for name, (goal, controls, images) in cases.items()}


def summarize(episodes, checks):
    windows = [window for e in episodes for window in e["windows"]]
    replies = [w[key] for w in windows for key in ("shot", "expired")]
    times = sorted(r["ns"] for r in replies)
    clicks = sum(r["tool"] == "click" for r in replies)
    hits = sum(w["hit"] for w in windows)
    current = sum(w["current_hit"] for w in windows)
    failures = [name for name, row in checks.items() if row["tool"] != "skip"]
    errors = sum(r["tool"] not in ("click", "skip") or r["late"] for r in replies)
    stale = sum(w["expired"]["tool"] != "skip" for w in windows)
    rate = hits / len(windows)
    precision = hits / clicks if clicks else None
    gain = (hits - current) / len(windows)
    passed = (rate >= .8 and precision is not None and precision >= .9 and gain >= .20
              and not failures and not errors and not stale)
    return dict(episodes=len(episodes), windows=len(windows), decisions=len(replies), clicks=clicks,
                hits=hits, hit_rate=rate, precision=precision, current_center_hits=current,
                gain=gain, expired_actions=stale, unexpected_or_late=errors,
                failed_exclusions=failures, passed=passed,
                latency_ms={str(p): times[ceil(p * len(times) / 100) - 1] / 1e6 for p in (50, 95, 99, 100)})


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seed", type=int, required=True)
    args = cli.parse_args()
    build, kit = args.build.resolve(), args.kit.resolve()
    receipt = json.loads((build / "build.json").read_bytes())
    modules = build / "modules"
    if digest(build / "sdcp-contest.ipynb") != receipt["notebook"]:
        raise ValueError("Notebook digest mismatch")
    if {p.name: digest(p) for p in modules.glob("*.py")} != receipt["files"]:
        raise ValueError("Staged module digests differ")
    ctx = get_context("spawn")
    channel, remote = ctx.Pipe()
    worker = ctx.Process(target=participant, args=(remote, modules, kit))
    worker.start()
    remote.close()
    try:
        rng = Random(args.seed)
        episodes = []
        verbs = ("Click", "Shoot", "Hit")
        for i, size in enumerate(SIZES):
            for j, color in enumerate(COLORS):
                verb = verbs[(i + j) % len(verbs)]
                episodes.append(episode(channel, rng.getrandbits(63), size, color, verb))
        checks = exclusions(channel, rng.getrandbits(63))
        channel.send(None)
    finally:
        channel.close()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.terminate()
            worker.join()
    if worker.exitcode:
        raise RuntimeError("Participant failed")
    summary = summarize(episodes, checks)
    report = dict(seed=args.seed, notebook=receipt["notebook"], referee=digest(Path(__file__)),
                  sdk={name: digest(kit / "gga" / name) for name in ("protocol.py", "inputs.py", "lockstep.py")},
                  python=sys.version.split()[0], pillow=pillow_version, fps=FPS, delay=GRID,
                  controls=CONTROLS, summary=summary, episodes=episodes, exclusions=checks)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
