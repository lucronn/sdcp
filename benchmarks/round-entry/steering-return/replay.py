"""Check opening steering and restart on the six-point round-permission camera."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image


TIMING = "a0adc85845cecdca5efe9e3a5118e40cbbf4c887010952aca33436e81c2cf302"
REFERENCE = "ea9c51e8235875195ced1276d42f164f4652171bf26337ff8c3b15b6e7a3087c"
COMPARE = "24bfe1393ea9182b03b458704e9c9466111a6089675f7ab2c75f38b041a097af"
REPORT = "d234e265dbd59b086638362d31189049be879fc6389806e89c6de81c9c71f34a"
SKIP = ["skip", {}]
LAUNCH = ["press_key", {"key": "Space", "hold_ms": 100}]
TURN = ["press_key", {"key": "Space", "hold_ms": 400}]


def source(args):
    rounds = args.benchmarks / "round-entry"
    args.out = rounds / "round-permission"
    assert sha256((args.out / "timing.py").read_bytes()).hexdigest() == TIMING
    reader = args.out / "compare.py"
    assert sha256(reader.read_bytes()).hexdigest() == COMPARE
    paired = run_path(str(reader))
    path = rounds / "short-press/study.py"
    assert sha256(path.read_bytes()).hexdigest() == paired["SHORT_PRESS"]
    study = run_path(str(path))
    load = study["load"]
    live = load(rounds / "named-controls/live.py", paired["LIVE"])
    camera = load(args.benchmarks / "unfamiliar-paddle/camera_replay.py", paired["CAMERA"])
    grader = load(rounds / "round-clauses/blind.py", study["GRADER"])
    opening = load(rounds / "single-opening/opening.py", grader.OPENING)
    opening.installed(args)
    from gga.protocol import ToolSpec

    reference = live.read(args.out / "timing-parent.json", REFERENCE)
    game = reference["game"]
    folder = args.out / "episodes" / game
    report = live.read(folder / "parent.json", REPORT)
    assert report["notebook"] == reference["player"]
    assert report["recorded"]["scores"]["60"]["points"] == 6
    assert live.digest(folder / "parent.tar.xz") == report["archive"]["sha256"]
    args.cases = live.read(args.out / "registration.json", report["registration"])["games"]
    reader = live.helpers(args).reader
    stream = paired["recording"](args, "parent", report, reader, camera.camera_turns, opening)
    # Exhaust the reader to verify all camera hashes, including the unused suffix.
    rows = [(turn, (packet, [ToolSpec(**t) for t in tools])) for turn, packet, tools in stream]
    assert len(rows) == 299
    expected = reference["arms"]["parent"]["start"]
    assert expected["matched"] == 238 and expected["difference"]["frame"] == 956
    assert rows[238][0]["request"] == expected["difference"]["request"]
    return opening.step, reference["instructions"], rows[:239]


def change_title(packet):
    with Image.open(BytesIO(packet["image"])) as image:
        width, height = image.size
        image.paste("black", (width // 4, height // 4, 3 * width // 4, height // 2))
        output = BytesIO()
        image.save(output, format="JPEG")
    edited = output.getvalue()
    assert edited != packet["image"]
    return dict(image=edited, frames=[(s, edited) for s, _ in packet["frames"]])


def measure(args):
    step, instructions, rows = source(args)
    from agent import Agent

    def prefix(controls, **info):
        player = Agent()
        for turn, (packet, tools) in rows[:-1]:
            if info:
                packet = dict(packet, info=dict(packet["info"], **info))
            reply = step(player, (packet, tools), controls)
            assert reply == turn["action"], (packet["frame"], controls, reply, turn)
            if packet["frame"] == 12:
                assert reply == TURN
        return player

    turn, request = rows[-1]
    packet, tools = request
    assert packet["frame"] == 956 and turn["action"] == SKIP
    paths = {}
    for label, controls in instructions.items():
        reply = step(prefix(controls), request, controls)
        assert reply == LAUNCH, (label, reply)
        paths[label] = dict(matched=len(rows) - 1, frame_12=TURN, frame_956=reply)

    controls = instructions["registered"]
    refused = dict(packet["last_action"], ok=False, error="refused")
    unstable = list(packet["frames"])
    unstable[0] = (unstable[0][0], rows[2][1][0]["image"])
    negatives = {}
    for label, changes in (
        ("changed_title", change_title(packet)),
        ("unstable_title", dict(frames=unstable)),
        ("refused_receipt", dict(last_action=refused)),
    ):
        reply = step(prefix(controls), request, controls, **changes)
        assert reply == SKIP, (label, reply)
        negatives[label] = reply

    goal = packet["info"]["description"].split(". ")[0] + "."
    no_offer = prefix(controls, description=goal)
    final = dict(packet, info=dict(packet["info"], description=goal))
    negatives["missing_offer"] = step(no_offer, (final, tools), controls)
    first = rows[0][1]
    for label, text in (
        ("conflicting_launch", controls.replace("tap of Space", "tap of Enter")),
        ("extra_key", controls + "\n[Enter] Jump"),
    ):
        negatives[label] = step(Agent(), first, text)

    stationary = Agent()
    assert step(stationary, first, controls) == LAUNCH
    assert step(stationary, rows[1][1], controls) == SKIP
    opening = first[0]["image"]
    released, tools = rows[2][1]
    negatives["no_departure"] = step(stationary, (released, tools), controls, image=opening,
                                     frames=[(s, opening) for s, _ in released["frames"]])
    assert all(action == SKIP for action in negatives.values()), negatives
    return dict(player=args.pin, reference=REFERENCE, report=REPORT, instructions=instructions,
                paths=paths, recorded_at_956=turn["action"], negatives=negatives, passed=True)


def wording(args):
    """Recheck candidate cameras after replacing only the opening sentence."""
    rounds = args.benchmarks / "round-entry"
    reader = rounds / "round-instructions/compare.py"
    opener = rounds / "single-opening/opening.py"
    assert sha256(reader.read_bytes()).hexdigest() == "c13115552b684040f909cbf448d1a23e25d2f375e9a6480f2a514e74841abdb7"
    assert sha256(opener.read_bytes()).hexdigest() == "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
    replay = run_path(str(reader))["replay"]
    run_path(str(opener))["installed"](args)
    from tempfile import TemporaryDirectory
    from evidence import Recordings
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    recorder = Recordings(args.benchmarks)
    root = args.cohort
    summary = json.loads((root / "summary.json").read_bytes())
    registration = (root / "registration.json").read_bytes()
    assert sha256(registration).hexdigest() == summary["registration"]
    plan = json.loads(registration)
    assert plan["players"]["candidate"] == args.pin
    results = {}
    for game, case in plan["games"].items():
        folder = root / "episodes" / game
        data = (folder / "candidate.json").read_bytes()
        assert sha256(data).hexdigest() == summary["games"][game]["live"]["candidate"]["report"]
        report = json.loads(data)
        assert report["notebook"] == args.pin and report["registration"] == summary["registration"]
        archive = folder / "candidate.tar.xz"
        assert sha256(archive.read_bytes()).hexdigest() == report["archive"]["sha256"]
        direct = case["usual_controls"]
        start = direct.replace(" or retry after game over", "")
        assert start != direct and direct.split("\n", 1)[1] == case["registry"]["controls"].split("\n", 1)[1]
        targets = dict(start=start, retry=direct)
        with TemporaryDirectory() as temp:
            camera = Path(temp) / "camera"
            assert recorder.restore(archive, ["candidate"], camera) == report["archive"]["pictures"]
            result = replay(judge, camera / "candidate", case, report["recorded"], "candidate",
                            targets, {key: [] for key in targets})
        results[game] = result["replies"]
    return dict(player=args.pin, registration=summary["registration"], games=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda p: Path(p).resolve(), metavar=name.upper())
    cli.add_argument("pin", metavar="PIN")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    cli.add_argument("--cohort", type=lambda p: Path(p).resolve())
    cli.add_argument("--cache", type=lambda p: Path(p).resolve())
    options = cli.parse_args()
    if bool(options.cohort) != bool(options.cache):
        cli.error("Supply the cohort folder and cache together")
    report = wording(options) if options.cohort else measure(options)
    print(json.dumps(report, indent=2, allow_nan=False))
