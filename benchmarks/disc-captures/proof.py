"""Reconstruct public SDK observations and check the emitted notebook offline."""

from argparse import ArgumentParser
from collections import Counter
from contextlib import chdir, redirect_stdout
from copy import copy
from functools import lru_cache, partial
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
import traceback


PARENT = "c729bf870aab5c6c76c7a2f65501a2abf6bb6920cdae1881ef31c58be4398fe4"
FULL = "disc-placement-20261223"
FIXED = "reversi-independent-opponent-20261223"
FILES = ("practice.json", "gga_run_details.json", "pictures.json", "turns.jsonl")
RECORDINGS = {
    "fixed": (FIXED + "/release", "development", "20d046cea7928b5f0f638d19a6c7306d9a679904b6a98a31cc5785cf9f6ceea5"),
    "wide": (FULL + "/full-release", "full_window", "c88876d1841c02d046a675030b35bb9fc7aa60d328e5c8e32a5ae44e320dcd12"),
    "clipped": (FULL + "/transfer-release", "transfer", "b1e49ad1a2d3175bf4eda50541a8d7a55d304d942b384bd60fa935d3a2b2dc24"),
    "played": (FULL + "/window-trial", "adjusted_full", "c2a039898c3bb000bbe53adc319062cb094f121d6ce0662f4c0b06914cb3de4f"),
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def restore(args, report):
    book = read(args.notebook)
    reader = args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    modules = {}
    for name, body in run_path(str(reader))["python_cells"](book):
        with Path(name).open("xb") as stream:
            stream.write(body)
        modules[name] = sha256(body).hexdigest()
    assert "agent.py" in modules and ("disc_board.py" in modules) == args.candidate
    kit = args.runs / FULL / "kit-full"
    sys.path[:0] = [str(Path.cwd()), str(kit)]
    from gga import protocol
    assert Path(protocol.__file__).resolve() == kit / "gga/protocol.py"
    assert protocol.API_VERSION == "1.3"
    sdk = digest(Path(protocol.__file__))
    assert sdk == digest(args.runs / FIXED / "organizer/gga/protocol.py")
    report.update(modules=modules, reader=digest(reader), api=protocol.API_VERSION, protocol=sdk)
    cell, = ("".join(c["source"]) for c in book["cells"] if c["id"] == "native-helpers")
    return cell


def compile_helpers(cell):
    namespace = {}
    with redirect_stdout(StringIO()):
        exec(compile(cell, "<native preparation>", "exec"), namespace)
    built = namespace["results"]
    assert built and all(built.values()), "Native helper preparation failed"
    return {name: digest(Path(name)) for name in sorted(built)}


def recording(args, audit, label, report):
    from gga.protocol import Observation
    path, grid, expected = RECORDINGS[label]
    folder = args.runs / path
    fingerprint = sha256(b"".join((folder / name).read_bytes() for name in FILES)).hexdigest()
    assert fingerprint == expected, "Recording identity changed"
    bench = args.benchmarks / "disc-placement"
    rect = audit["GRIDS"][grid]
    if label == "fixed":
        card = read(bench / "fixed-depth/mac-results.json")["release"]
    else:
        card = read(bench / "results.json")[grid]["trial" if label == "played" else "release"]
    study = bench / "window" if label == "played" else bench
    identity = read(study / "builds.json")["trial" if label == "played" else "release"]
    counted = audit["assess_run"](folder, identity, rect)
    assert counted == card, "Camera recount differs from the published result"
    assert card["turns"] == 299 and card["frames"] == 1196 and card["following_acknowledgments"] == 298
    assert not any(card[key] for key in ("errors", "refused", "dropped", "relaunches", "unreconciled_frames"))
    if label == "played":
        assert card["terminal"] and len(card["verified_moves"]) == 60
    else:
        assert card["tools"] == {"skip": 299} and card["pictured_positions"] == 1
        assert card["last_visible_count"] == {"black": 2, "white": 2}
        assert card["unseen_or_uncertain_cells"] == (15 if label == "clipped" else 0)
    report["recordings"][label] = dict(fingerprint=fingerprint, recount=card)

    @lru_cache(maxsize=256)
    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    rows = read(folder / "pictures.json")
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    observations = []
    for i, (row, turn) in enumerate(zip(rows, turns, strict=True)):
        frame = (i + 1) * 4
        assert row["frame"] == turn["frame"] == frame and row["seconds"] == turn["seconds"] == frame / 20
        assert row["image"] == turn["image_sha256"] == row["recent"][-1][1]
        assert [s for s, key in row["recent"]] == [j / 20 for j in range(frame - 3, frame + 1)]
        assert turn["relay_ms"] < 200
        ack = turn["previous"]
        if i:
            assert ack["ok"] is True and not ack["error"] and ack["tool"] == turns[i - 1]["tool"]
            assert frame - 4 <= ack["run_frame"] <= ack["received_frame"] < ack["frame"] == frame
        else:
            assert not ack
        info = {**rows[0]["info"], **(row["info"] or {}), "remaining_s": round(60 - row["seconds"], 5)}
        assert (info["fps"], info["grid_frames"]) == (20, 4)
        assert not {"title", "genre", "game_id"}.intersection(info)
        observations.append(Observation(image=jpeg(row["image"]), elapsed_s=row["seconds"], frame=frame,
            frames=[(t, jpeg(key)) for t, key in row["recent"]], held=row["held"], last_action=ack, info=info))
    return observations, rect


def replay(observations, *, description=None, adapt_receipts=False):
    from agent import Agent
    from gga.protocol import tools, validate
    player = Agent()
    info = observations[0].info
    size = info["width"], info["height"]
    catalog = tools(*size)
    answers = []
    for packet in observations:
        obs = copy(packet)
        if description is not None:
            obs.info = dict(packet.info, description=description)
        if answers and adapt_receipts:
            # Counterfactual tests keep the camera fixed and acknowledge the tested tool.
            obs.last_action = dict(packet.last_action, tool=answers[-1]["tool"])
        action = player.step(obs, catalog)
        params = validate(action.tool, action.params, *size)
        assert params == action.params
        answers.append(dict(frame=packet.frame, tool=action.tool, params=params))
    return answers


def legal_click(audit, obs, rect, answer, side):
    board = audit["cells"](obs.image, rect)
    assert "?" not in board and answer["tool"] == "click" and answer["frame"] == obs.frame
    x, y = answer["params"]["x"], answer["params"]["y"]
    assert type(x) is int and type(y) is int
    left, top, pitch = rect
    col, row = (x - left) // pitch, (y - top) // pitch
    assert 0 <= col < 8 and 0 <= row < 8
    assert max(abs(x - left - (col + .5) * pitch), abs(y - top - (row + .5) * pitch)) <= 3
    square = 8 * row + col
    choices = audit["moves"](board, side)
    assert square in choices
    return dict(answer=answer, side=side, cell=square, legal=sorted(choices))


def candidate_checks(audit, cameras, checks):
    from disc_board import disc_side, native_chooser
    assert native_chooser() is not None
    for name in ("fixed", "wide"):
        obs, rect = cameras[name]
        actions = replay(obs, adapt_receipts=True)
        first = legal_click(audit, obs[0], rect, actions[0], "B")
        assert all(a["tool"] == "skip" for a in actions[1:])
        checks[name + "_pending"] = dict(first=first, following_skips=len(actions) - 1)
    clipped, _ = cameras["clipped"]
    assert all(a["tool"] == "skip" for a in replay(clipped))
    checks["clipped_skips"] = len(clipped)

    wide, rect = cameras["wide"]
    controls, goal = wide[0].info["controls"], wide[0].info["description"]
    rule = goal.removeprefix("As black, ")
    rejected = []
    for case, description in {
        "two_sides": goal + " You play white.",
        "same_side": goal + " The computer plays black.",
        "choice_of_sides": "You play black or white. " + rule,
        "both_sides": "You play black and white. " + rule,
        "missing_role": rule,
        "missing_rule": "As black, have the most disks when neither side can move.",
    }.items():
        assigned = disc_side(controls, description)
        answer, = replay(wide[:1], description=description)
        checks[case] = dict(description=description, assigned=assigned, answer=answer)
        if assigned is not None or answer["tool"] != "skip":
            rejected.append(case)
    assert not rejected, rejected

    played, _ = cameras["played"]
    assert played[0].image == wide[0].image
    white = goal.replace("As black", "As white").replace("white disks", "black disks")
    assert disc_side(controls, white) == "white"
    actions = replay(played[:3], description=white, adapt_receipts=True)
    assert [a["tool"] for a in actions[:2]] == ["skip", "skip"]
    checks["white"] = dict(waited=[4, 8], reply=legal_click(audit, played[2], rect, actions[2], "W"))

    # Drop the intervening placements from the camera and present an impossible jump.
    assert audit["cells"](played[7].image, rect).count(".") == 56
    jump = replay([played[0], played[7]], adapt_receipts=True)
    assert [a["tool"] for a in jump] == ["click", "skip"]
    checks["discontinuous"] = jump


def compare_log(game, benchmarks, notebook):
    """Replay a completed game whose request ledger includes serialized wire hashes."""
    from agent import Agent
    from gga.protocol import Observation, ToolSpec
    from kaggle_evaluation.core.relay import Client

    practice = read(game / "practice.json")
    assert practice["notebook_sha256"] == notebook and practice["steps"] == 299
    reader = benchmarks / "unfamiliar-paddle/camera_replay.py"
    camera_turns = run_path(str(reader))["camera_turns"]
    calls = camera_turns(game, 299, partial(Client.serialize_request, None))
    player = Agent()
    actions = Counter()
    for frame, (turn, _, fields, tools, _) in zip(range(4, 1200, 4), calls, strict=True):
        assert turn["frame"] == frame
        action = player.step(Observation(**fields), [ToolSpec(**tool) for tool in tools])
        assert (action.tool, action.params) == (turn["tool"], turn["params"]), frame
        actions[action.tool] += 1
    return dict(seed=practice["seed"], matched=sum(actions.values()), tools=dict(actions), reader=digest(reader),
                requests=digest(game / "camera-requests.jsonl"), turns=digest(game / "turns.jsonl"))


def measure(args, report):
    if not args.candidate:
        selected = read(args.benchmarks / "direction-sentences/selection.json")["selected_for_practice"]
        assert report["notebook"] == PARENT == selected
    cell = restore(args, report)
    referee = args.benchmarks / "disc-placement/assess.py"
    report["judge"] = digest(referee)
    audit = run_path(str(referee))
    labels = RECORDINGS if args.candidate else ("fixed", "wide")
    cameras = {label: recording(args, audit, label, report) for label in labels}
    checks = report["checks"]
    if args.candidate:
        # Load the real Python fallback before the native library exists.
        from disc_board import native_chooser
        assert native_chooser() is None
        for name in ("fixed", "wide"):
            obs, rect = cameras[name]
            answer, = replay(obs[:1])
            checks[name + "_fallback"] = legal_click(audit, obs[0], rect, answer, "B")
        native_chooser.cache_clear()
    report["helpers"] = compile_helpers(cell)
    if args.candidate:
        candidate_checks(audit, cameras, checks)
        if args.live:
            report["live_replays"] = []
            for game in args.live:
                report["live_replays"].append(compare_log(game, args.benchmarks, report["notebook"]))
    else:
        for name, (obs, rect) in cameras.items():
            answers = replay(obs)
            board = audit["cells"](obs[0].image, rect)
            legal = sorted(audit["moves"](board, "B"))
            checks[name] = dict(legal_openers=legal, tools=dict(Counter(a["tool"] for a in answers)),
                                replies=sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest())
            assert len(legal) == 4 and checks[name]["tools"] == {"skip": 299}
        report["missed_decisions"] = sum(c["tools"]["skip"] for c in checks.values())
    for name, identity in report["modules"].items():
        if name[:-3] in sys.modules:
            path = Path(sys.modules[name[:-3]].__file__).resolve()
            assert path == Path.cwd() / name and digest(path) == identity
    report["passed"] = True


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("runs", "benchmarks", "notebook", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    cli.add_argument("--candidate", action="store_true")
    cli.add_argument("--live", type=lambda value: Path(value).resolve(), action="append", metavar="GAME",
                     help="Additionally match each action in this candidate's recording (repeatable)")
    args = cli.parse_args()
    if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
        cli.error("Use -I -B with assertions enabled")
    if args.output.exists():
        cli.error("Use a new output file")
    if args.live and not args.candidate:
        cli.error("Use --candidate when matching live recordings")
    report = dict(passed=False, candidate=args.candidate, python=sys.version.split()[0],
                  proof=digest(Path(__file__)), recordings={}, checks={}, errors=[])
    try:
        report["notebook"] = digest(args.notebook)
        with TemporaryDirectory(dir=args.output.parent) as stage, chdir(stage):
            measure(args, report)
    except Exception as error:
        frame = traceback.extract_tb(error.__traceback__)[-1]
        report["errors"].append(dict(type=type(error).__name__, file=Path(frame.filename).name,
                                     function=frame.name, line=frame.lineno))
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(json.dumps({k: v for k, v in report.items() if k not in ("modules", "recordings", "helpers")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
