"""Check board starts against SDK observations and archived first moves."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
from runpy import run_path
import sys
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont


PARENT = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
KIT = "bar-redraw-20261227/rebuilt/selected/kit"
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
SKIP = ("skip", {})


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(args):
    book = (args.player / "sdcp-contest.ipynb").read_bytes()
    reader = args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    files = dict(run_path(str(reader))["python_cells"](json.loads(book)))
    source = (args.player / "modules").resolve()
    kit = (args.runs / KIT).resolve()
    for name, body in files.items():
        require((source / name).read_bytes() == body, f"Different notebook module {name}")
    sys.path[:0] = [str(source), str(kit)]
    from gga import protocol
    import agent

    require(Path(agent.__file__).resolve().parent == source, "Unexpected player")
    require(Path(protocol.__file__).resolve().parent == kit / "gga", "Unexpected SDK")
    return dict(notebook=digest(book), agent=digest(files["agent.py"]), api=protocol.API_VERSION,
                protocol=digest(Path(protocol.__file__).read_bytes()), font=digest(args.font.read_bytes()))


def menu(size, font, centers, label="Play", width=240, height=80):
    image = Image.new("RGB", size, "#192D59")
    draw = ImageDraw.Draw(image)
    for x, y in centers:
        draw.rounded_rectangle((x - width // 2, y - height // 2,
                                x + width // 2 - 1, y + height // 2 - 1),
                               radius=12, fill="#18954A")
        draw.text((x, y), label, fill="white", font=font, anchor="mm")
    data = BytesIO()
    image.save(data, "JPEG", quality=85)
    return data.getvalue()


def stalled(ref, brief, kind, size, jpeg, seconds, parent):
    from agent import Agent

    player = Agent()
    actions = []
    pointer = None
    tool = "skip"
    frames = range(4, seconds * 20, 4)
    for frame in frames:
        receipt = ref.acknowledgment(frame, tool) if frame > 4 else {}
        obs = ref.packet(brief, jpeg, frame, size, receipt)
        obs.info["remaining_s"] = seconds - frame / 20
        obs.held["pointer"] = pointer
        tool, params = ref.step(player, obs)
        if tool != "skip":
            require(not parent and frame == 4 and tool == "click" and params.get("button", "left") == "left",
                    f"{kind} {frame}: {tool} {params}")
            pointer = [params["x"], params["y"]]
            require(abs(pointer[0] - size[0] // 2) < 120 and abs(pointer[1] - size[1] // 2) < 40,
                    f"{kind} clicked outside Play")
            actions.append(dict(frame=frame, tool=tool, params=params))
    route = getattr(player.unfamiliar, kind)
    require(route is not None and len(actions) == int(not parent), f"{kind} missing expected route or action")
    return dict(**brief, viewport=size, title=digest(jpeg), planner=type(route).__name__,
                calls=len(frames), skips=len(frames) - len(actions), actions=actions)


def exercise(ref, kind, base, brief, jpeg, font, source):
    from agent import Agent

    size, board, first_frame, first = source
    left = size[0] // 3, size[1] // 3
    right = size[0] - left[0], size[1] - left[1]
    blank = menu(size, font, [])
    start = menu(size, font, [right], "Start", 288, 96)
    play = menu(size, font, [left], "Play", 208, 72)
    alternate = dict(base, controls="Click Start to begin. " + base["controls"])

    def check(player, obs, expected, case):
        reply = ref.step(player, obs)
        require(reply == expected, f"{kind} {case} at {obs.frame}: {reply} expected {expected}")

    def launch(player, instructions, picture, center):
        obs = ref.packet(instructions, picture, 4, size)
        tool, params = ref.step(player, obs)
        require(tool == "click" and params.get("button", "left") == "left",
                f"{kind} missing opening click at {center}: {tool} {params}")
        point = [params["x"], params["y"]]
        require(all(abs(p - c) < 30 for p, c in zip(point, center)), f"{kind} missed label: {point}")
        return point

    def opening(player, instructions, at, pointer):
        for frame in range(at, at + first_frame, 4):
            obs = ref.packet(instructions, board, frame, size)
            obs.held["pointer"] = pointer
            expected = first if frame == at + first_frame - 4 else SKIP
            check(player, obs, expected, "first move")
        return frame

    result = dict(board=digest(board), action=first, direct=opening(Agent(), brief, 4, None))
    for label, instructions, picture, center in (("Play", brief, play, left),
                                                  ("Start", alternate, start, right)):
        player = Agent()
        point = launch(player, instructions, picture, center)
        receipt = ref.acknowledgment(8, "click")
        for frame in range(8, 32, 4):
            image = picture if frame < 20 else blank
            obs = ref.packet(instructions, image, frame, size, receipt if frame == 8 else None)
            obs.held["pointer"] = point
            check(player, obs, SKIP, "delayed board")
        moved = opening(player, instructions, 32, point)
        result[label] = dict(title=digest(picture), center=center, point=point,
                             acknowledged=receipt["run_frame"], visible=32, first_move=moved)
        require(launch(player, instructions, picture, center) == point, f"{kind} reset")

    negatives = {
        "missing command": "",
        "conflicting labels": "Click Play to start. Click Start to begin. ",
        "conflicting key": "Click Play to start. Press Enter to start. ",
        "negation": "Do not click Play to start. ",
        "restart": "Click Play to restart. ",
        "nameless": "Click to start. ",
    }
    pictures = {
        "blank": blank,
        "absent label": menu(size, font, [left], ""),
        "wrong label": start,
        "duplicate labels": menu(size, font, [left, right]),
    }
    cases = [*negatives, *pictures, "missing frame", "moving frames", "duplicate timestamp",
             "held key", "held button", "active program", "pending step"]
    for case in cases:
        player = Agent()
        controls = negatives.get(case, "Click Play to start. ") + base["controls"]
        for frame in (4, 8, 12):
            obs = ref.packet(dict(base, controls=controls), pictures.get(case, jpeg), frame, size)
            if case == "missing frame":
                obs.frames.pop(1)
            elif case == "moving frames":
                obs.frames[1] = (obs.frames[1][0], play)
            elif case == "duplicate timestamp":
                obs.frames[1] = obs.frames[0]
            elif case == "held key":
                obs.held["keys"] = ["ArrowLeft"]
            elif case == "held button":
                obs.held["buttons"] = ["left"]
            elif case == "active program":
                obs.program_left_s = .2
            elif case == "pending step":
                obs.program = [dict(keys=[], buttons=["left"], x=30, y=20,
                                    start_frame=frame, end_frame=frame + 2)]
            check(player, obs, SKIP, case)
    result["withheld"] = cases

    clean = ref.acknowledgment(8, "click")
    receipts = {
        "missing": {}, "failed": dict(clean, ok=False), "stale": dict(clean, run_frame=4),
        "wrong frame": dict(clean, frame=7), "wrong tool": dict(clean, tool="press_key"),
        "replaced": dict(clean, replaced=True), "dropped": dict(clean, dropped=[{"code": "input_failed"}]),
        "wrong pointer": clean, "missing pointer": clean,
    }
    for case, receipt in receipts.items():
        player = Agent()
        point = launch(player, brief, play, left)
        if case == "wrong pointer":
            point = [0, 0]
        elif case == "missing pointer":
            point = None
        for frame in (8, 12, 16, 20):
            obs = ref.packet(brief, board, frame, size, receipt if frame == 8 else None)
            obs.held["pointer"] = point
            check(player, obs, SKIP, case + " after click")
    result["blocked_after_click"] = list(receipts)
    return result


def pointer_checks(args, notebook):
    """Replay the 104 issue 361 layouts with the released referee and seed."""
    bench = args.benchmarks.resolve()
    sys.path.extend(str(bench / name) for name in ("directed-drags", "unfamiliar-game-coverage"))
    import target_trials

    drags = SimpleNamespace(**run_path(str(bench / "directed-drags/transfer.py")))
    referee = SimpleNamespace(**run_path(str(bench / "pointer-openings/transfer.py")))
    seed = 252661220261563
    episodes = {"target": [], "drag": []}
    with drags.frozen(args.player, args.runs / KIT, notebook) as channel:
        for case, title, packets in referee.layouts(Random(seed), target_trials, drags):
            episodes[case["family"]].append(referee.play(channel, case, title, packets, drags))
    result = dict(seed=seed)
    for family, count in (("target", 48), ("drag", 56)):
        summary = result[family] = referee.summarize(episodes[family])
        require(summary["passed"] and summary["results"]["hit"] == count, f"{family}: {summary}")
    return result


def main(args):
    result = load(args)
    parent = result["notebook"] == PARENT
    previous = args.benchmarks / "board-starts"
    ref = SimpleNamespace(**run_path(str(previous / "proof.py")))
    freeze = (previous / "freeze.json").read_bytes()
    result["freeze"] = digest(freeze)
    font = ImageFont.truetype(str(args.font), 40)
    games = result["games"] = {}
    for name, case in json.loads(freeze)["cases"].items():
        kind = {"walk": "crates", "field": "minefield"}.get(name, name)
        size = tuple(case["viewport"])
        center = size[0] // 2, size[1] // 2
        jpeg = menu(size, font, [center])
        start, controls = case["controls"].split(". ", 1)
        require(start == f"Press {case['key']} to start", f"{kind} changed prompt")
        base = dict(description=case["description"], controls=controls)
        brief = dict(base, controls="Click Play to start. " + controls)
        games[kind] = stalled(ref, brief, kind, size, jpeg, case["seconds"], parent)
        if not parent:
            folder, _, archive = ref.CASES[kind]
            source = ref.opening(args.runs / folder / archive, base)
            require(source[0] == size, f"{kind} mismatched viewport")
            games[kind]["buttons"] = exercise(ref, kind, base, brief, jpeg, font, source)
            for key in ("Space", "Enter"):
                keyboard = dict(base, controls=f"Press {key} to start. " + controls)
                games[kind][key] = ref.exercise(keyboard, key, kind, source)
    result["pointer_openings"] = pointer_checks(args, result["notebook"])
    result["calls"] = sum(row["calls"] for row in games.values())
    result["skips"] = sum(row["skips"] for row in games.values())
    result["clicks"] = result["calls"] - result["skips"]
    require(result["calls"] == 496 and result["clicks"] == (0 if parent else 4), "Incomplete run")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(result["notebook"], result["skips"], "skips", result["clicks"], "clicks")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("player", "runs", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--font", type=Path, default=Path(FONT))
    main(cli.parse_args())
