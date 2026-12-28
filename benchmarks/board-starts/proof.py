"""Exercise the emitted board players on SDK packets made from titles and archived openings."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from time import perf_counter

from PIL import Image, ImageDraw


PARENT = "04e4ba1f4ba919a8aec3a59d41c652ac3d7c15825dc169757d51404bff2de441"
CASES = {
    "discs": ("reversi-independent-opponent-20261223", "organizer", "trial"),
    "columns": ("column-board-20261224", "transfer-offline-organizer", "offline-trial"),
    "crates": ("crate-push-20261221", "kit", "trial"),
    "minefield": ("pictured-minefield-20261221", "kit", "trial-a"),
}


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def title(key, size=(640, 400)):
    image = Image.new("RGB", size, "#192D59")
    ImageDraw.Draw(image).text((size[0] // 2 - 90, size[1] // 2 - 12), f"Press {key} to start", fill="white")
    data = BytesIO()
    image.save(data, "JPEG")
    return data.getvalue()


def load(args):
    book = (args.player / "sdcp-contest.ipynb").read_bytes()
    reader = args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    files = dict(run_path(str(reader))["python_cells"](json.loads(book)))
    source = args.player / "source"
    if not source.is_dir():
        source = args.player / "modules"
    for name, body in files.items():
        require((source / name).read_bytes() == body, f"Different notebook module {name}")
    kit = args.runs.joinpath(*CASES["discs"][:2])
    sys.path[:0] = [str(source.resolve()), str(kit.resolve())]
    from gga import protocol
    import agent

    require(Path(agent.__file__).resolve().parent == source.resolve(), "Unexpected player")
    require(Path(protocol.__file__).resolve().parent == kit.resolve() / "gga", "Unexpected SDK")
    return dict(notebook=digest(book), agent=digest(files["agent.py"]), api=protocol.API_VERSION,
                protocol=digest(Path(protocol.__file__).read_bytes()))


def packet(brief, jpeg, frame, size=(640, 400), receipt=None):
    from gga.protocol import Observation

    info = dict(brief, width=size[0], height=size[1], remaining_s=round(30 - frame / 20, 1),
                fps=20, grid_frames=4, watchdog_frames=200, max_steps=200, max_keys=8)
    if receipt is None:
        receipt = {} if frame == 4 else acknowledgment(frame, "skip")
    return Observation(image=jpeg, elapsed_s=frame / 20, frame=frame, info=info,
                       frames=[(n / 20, jpeg) for n in range(frame - 3, frame + 1)],
                       held=dict(keys=[], buttons=[], pointer=None), last_action=receipt)


def acknowledgment(frame, tool="press_key"):
    return dict(tool=tool, frame=frame, ok=True, error=None, run_frame=frame - 3,
                received_frame=frame - 3, wall_latency_s=.006)


def step(player, obs):
    from gga.protocol import tools, validate

    size = obs.info["width"], obs.info["height"]
    action = player.step(obs, tools(*size))
    return action.tool, validate(action.tool, action.params, *size)


def baseline(brief, key, specialist):
    from agent import Agent, round_binding

    require(round_binding(brief["controls"]) == (key, True), "Unsupported binding")
    raw = title(key)
    player = Agent()
    start = perf_counter()
    for f in range(4, 600, 4):
        require(step(player, packet(brief, raw, f)) == ("skip", {}), f"Unexpected input {specialist} {f}")
    elapsed = perf_counter() - start
    route = getattr(player.unfamiliar, specialist)
    require(route is not None, f"Did not route {specialist}")
    return dict(title=digest(raw), planner=type(route).__name__, calls=149, skips=149,
                seconds=round(elapsed, 4))


SKIP = ("skip", {})


def opening(folder, base):
    picture = json.loads((folder / "pictures.json").read_bytes())[0]
    require(all(picture["info"][k] == v for k, v in base.items()), "Mismatched game instructions")
    raw = (folder / "pictures" / (picture["image"] + ".jpg")).read_bytes()
    require(digest(raw) == picture["image"], "Altered opening JPEG")
    with (folder / "turns.jsonl").open() as turns:
        first = next(row for row in map(json.loads, turns) if row["tool"] != "skip")
    require(first["frame"] in (4, 8), "No recorded opening input")
    size = picture["info"]["width"], picture["info"]["height"]
    return size, raw, first["frame"], (first["tool"], first["params"])


def exercise(brief, key, kind, source):
    from agent import Agent

    size, board, original_frame, first = source
    waiting = title(key, size)
    prompt = ("press_key", {"key": key})
    other = "Enter" if key == "Space" else "Space"
    changed = title(other, size)
    passed = []

    def check(control, expected, case, frame):
        require(control == expected, f"{kind} {key} {case} frame {frame}: {control} expected {expected}")

    def start(player, jpeg, viewport):
        for frame in (4, 8):
            reply = step(player, packet(brief, jpeg, frame, viewport))
            if reply != SKIP:
                check(reply, prompt, "start", frame)
                return frame
        raise ValueError(f"{kind} {key} did not issue the start")

    def play(player, first_frame, case):
        for f in range(first_frame, first_frame + 24, 4):
            reply = step(player, packet(brief, board, f, size))
            if reply != SKIP:
                check(reply, first, case, f)
                return f
        raise ValueError(f"{kind} {key} {case} did not play")

    # Repeat the predecessor's full static title with one acknowledged start.
    player = Agent()
    still = title(key)
    sent = start(player, still, (640, 400))
    for f in range(sent + 4, 600, 4):
        receipt = acknowledgment(f) if f == sent + 4 else None
        check(step(player, packet(brief, still, f, receipt=receipt)), SKIP, "prolonged title", f)
    passed.append("one launch in 149 requests")

    # An elapsed-time reset must clear the completed launch on the same agent.
    launch = start(player, waiting, size)
    ack = acknowledgment(launch + 4)
    ack.update(run_frame=launch + 3, received_frame=launch + 3)
    for f in range(launch + 4, launch + 28, 4):
        raw = waiting if f < launch + 16 else changed
        obs = packet(brief, raw, f, size, ack if f == launch + 4 else None)
        if f == launch + 4:
            obs.held["keys"] = [key]
            obs.program = [dict(keys=[key], buttons=[], x=None, y=None, start_frame=f, end_frame=f + 2)]
            obs.program_left_s = .1
        check(step(player, obs), SKIP, "receipt before board", f)
    moved = play(player, launch + 28, "visible board after delay")
    passed.extend(["episode reset", "late accepted start", "changed title", "delayed board"])
    ready = play(Agent(), 4, "already playable")
    require(ready == original_frame, f"{kind} delayed the visible opening")
    passed.append("preserved first move and timing")

    for case in ("missing", "failed", "stale", "wrong tool", "replaced"):
        player = Agent()
        f = start(player, waiting, size) + 4
        receipt = acknowledgment(f)
        altered = {"missing": {}, "failed": dict(receipt, ok=False),
                   "stale": dict(receipt, run_frame=f - 5), "wrong tool": dict(receipt, tool="skip"),
                   "replaced": dict(receipt, replaced=True)}[case]
        for now in range(f, f + 16, 4):
            raw = waiting if now == f else board
            obs = packet(brief, raw, now, size, altered if now == f else None)
            check(step(player, obs), SKIP, case + " receipt", now)
        passed.append(case + " receipt")

    for case in ("held key", "held button", "missing picture", "duplicate timestamp",
                 "moving picture", "conflict", "negated start", "restart only"):
        player = Agent()
        controls = brief["controls"]
        if case == "conflict":
            controls += f" Press {other} to start."
        if case == "negated start":
            controls = controls.replace("Press ", "Do not press ", 1)
        if case == "restart only":
            controls = controls.replace("to start.", "to restart.", 1)
        for f in (4, 8, 12):
            obs = packet(dict(brief, controls=controls), waiting, f, size)
            if case == "held key":
                obs.held["keys"] = ["ArrowLeft"]
            elif case == "held button":
                obs.held["buttons"] = ["left"]
            elif case == "missing picture":
                obs.frames.pop(1)
            elif case == "duplicate timestamp":
                obs.frames[1] = obs.frames[0]
            elif case == "moving picture":
                obs.frames[1] = (obs.frames[1][0], board)
            check(step(player, obs), SKIP, case, f)
        passed.append(case)
    return dict(title=digest(still), calls=149, starts=1, start_frame=sent,
                board=digest(board), viewport=size, immediate=ready, acknowledged=launch + 3,
                first_visible=launch + 28, first_move=moved, action=first, checks=passed)


def main(args):
    result = load(args)
    result["games"] = {}
    for kind, (folder, kit, archive) in CASES.items():
        metadata = (args.runs / folder / kit / "games.json").read_bytes()
        game, = json.loads(metadata)["games"].values()
        base = {k: game[k] for k in ("description", "controls")}
        row = result["games"][kind] = dict(registry=digest(metadata), **base)
        if result["notebook"] != PARENT:
            source = opening(args.runs / folder / archive, base)
        for key in ("Space", "Enter"):
            brief = dict(base, controls=f"Press {key} to start. " + base["controls"])
            if result["notebook"] == PARENT:
                row[key] = baseline(brief, key, kind)
            else:
                row[key] = exercise(brief, key, kind, source)
    if result["notebook"] == PARENT:
        result["skips"] = sum(r[k]["skips"] for r in result["games"].values() for k in ("Space", "Enter"))
    with args.output.open("x") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(result["notebook"], result.get("skips", "passed"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("player", "runs", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    main(cli.parse_args())
