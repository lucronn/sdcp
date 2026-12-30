"""Check earlier decision prefixes or replay every candidate reply on a new cohort."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image


SOURCE = "37388b9bf120ff15efe08f2adc06cc691a6292757b1a16c5bf66aae50c83d4fa"
PREVIOUS = "6fed1f543ebe03d932679c09ea82181b06f071fafee42c01f36d9c6b60735fea"
SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
R58 = "1cfd98e53d1e3a76611ef86494edd12f8a7b70b3a826cbf59e2c79ab28585a47"
SKIP = ["skip", {}]


class Cameras:
    def __init__(self, args):
        rounds = args.benchmarks / "round-entry"
        self.prior = rounds / "steering-return"
        path = rounds / "short-press/study.py"
        assert sha256(path.read_bytes()).hexdigest() == SHORT_PRESS
        study = run_path(str(path))
        load = study["load"]
        previous = load(self.prior / "replay.py", PREVIOUS)
        self.compare = load(rounds / "round-permission/compare.py", previous.COMPARE)
        self.live = load(rounds / "named-controls/live.py", self.compare.LIVE)
        self.reader = self.live.helpers(args).reader
        self.camera = load(args.benchmarks / "unfamiliar-paddle/camera_replay.py", self.compare.CAMERA)
        grader = load(rounds / "round-clauses/blind.py", study["GRADER"])
        self.opening = load(rounds / "single-opening/opening.py", grader.OPENING)
        self.installed = self.opening.installed(args)

    def rows(self, root, game, summary, pin):
        from action_receipt import applied
        from gga.protocol import ToolSpec

        plan = self.live.read(root / "registration.json", summary["registration"])
        assert summary["players"] == plan["players"] and plan["players"]["candidate"] == pin
        assert summary["freeze"] == plan["freeze"] and summary["games"].keys() == plan["games"].keys()
        case = plan["games"][game]
        arm = summary["games"][game]["live"]["candidate"]
        folder = root / "episodes" / game
        report = self.live.read(folder / "candidate.json", arm["report"])
        card = report["recorded"]
        assert report["game"] == game == case["game"] and report["role"] == "candidate"
        assert report["seed"] == case["seed"] == card["seed"]
        assert report["registration"] == summary["registration"]
        assert report["notebook"] == card["notebook"] == pin
        if pin == self.installed["notebook"]:
            assert card["agent"] == self.installed["modules"]["agent.py"]
        assert card["steps"] == 299 and card["receipts"] == 298 and card["pictures"] == 1196
        assert report["archive"] == arm["archive"]
        assert self.live.digest(folder / "candidate.tar.xz") == arm["archive"]["sha256"]

        # The pinned recorder reads one game at a time. Exhaust it even for a prefix test
        # so it verifies all request hashes and action totals before testing the player.
        self.compare.GAME = game
        args = SimpleNamespace(out=root, cases=plan["games"])
        stream = self.compare.recording(args, "candidate", report, self.reader, self.camera.camera_turns, self.opening)
        rows = []
        for turn, packet, catalog in stream:
            frame = packet["frame"]
            receipt = packet["last_action"]
            if rows:
                assert not receipt.get("refused") and applied(receipt, rows[-1][0]["action"][0], frame - 4, frame)
            else:
                assert receipt == {}
            rows.append((turn, packet, [ToolSpec(**tool) for tool in catalog]))
        assert len(rows) == 299
        return rows


def decision(step, player, packet, tools):
    """Compare one reply with the fallback starting from the same accepted history."""
    from agent import RouteTurn

    choose = RouteTurn.choose
    calls = []

    def observe(obs):
        choice = choose(obs)
        calls.append(choice)
        return choice

    shadow = deepcopy(player)
    controls = packet["info"]["controls"]
    with patch.object(RouteTurn, "choose", staticmethod(observe)):
        reply = step(player, (packet, tools), controls)
    if not calls:
        return reply, None, None
    choice, = calls
    with patch.object(RouteTurn, "choose", staticmethod(lambda obs: None)):
        baseline = step(shadow, (packet, tools), controls)
    if choice is None:
        assert baseline == reply
    else:
        assert choice.side in (-1, 1) and type(choice.hold) is int and choice.hold >= 0
        expected = ["press_key", dict(key="Space", hold_ms=choice.hold * 50)] if choice.hold else SKIP
        assert reply == expected, (packet["frame"], choice, reply)
    if reply == baseline:
        return reply, choice, None
    event = dict(frame=packet["frame"], reply=reply, baseline=baseline, **choice._asdict())
    return reply, choice, event


def negatives(step, before, packet, tools, baseline):
    frame = packet["frame"]
    info = packet["info"]
    receipt = packet["last_action"]
    active = dict(keys=["Space"], buttons=[], start_frame=frame, end_frame=frame + 4)
    without_key = [tool for tool in tools if tool.name != "press_key"]
    assert len(without_key) < len(tools)
    edits = {
        "refused": dict(last_action=dict(receipt, ok=False, refused=True, error="refused")),
        "missing_receipt": dict(last_action={}),
        "late_receipt": dict(last_action=dict(receipt, received_frame=frame + 1)),
        "missing_picture": dict(frames=packet["frames"][1:]),
        "held": dict(held=dict(packet["held"], keys=["Space"])),
        "program": dict(program=[active], program_left_s=.2),
        "missing_tool": {},
        "changed_action": dict(info=dict(info, controls=info["controls"].splitlines()[0] + "\n[Hold]\n Fire")),
    }
    checks = {}
    for name, changes in edits.items():
        catalog = without_key if name == "missing_tool" else tools
        action, choice, event = decision(step, deepcopy(before), dict(packet, **changes), catalog)
        assert action == SKIP and choice is None and event is None, (name, action, choice)
        checks[name] = action

    # Removing the field or its motion must restore the original timed reply.
    blank = BytesIO()
    Image.new("RGB", (info["width"], info["height"]), "white").save(blank, "JPEG")
    for name, jpeg in (("blank", blank.getvalue()), ("stationary", packet["image"])):
        edited = dict(packet, image=jpeg, frames=[(t, jpeg) for t, _ in packet["frames"]])
        action, choice, event = decision(step, deepcopy(before), edited, tools)
        assert action == baseline and choice is None and event is None, (name, action, baseline)
        checks[name] = action
    return checks


def prior(cameras, pin):
    from agent import Agent

    step = cameras.opening.step
    outcome = cameras.live.read(cameras.prior / "outcome.json", SOURCE)
    prefixes = {}
    actions = None
    for name in ("fresh-1", "fresh-2"):
        root = cameras.prior / name
        summary = cameras.live.read(root / "summary.json", outcome["summaries"][name])
        rows = cameras.rows(root, "notturn", summary, R58)
        original = [turn["action"] for turn, _, _ in rows]
        if actions is not None:
            assert actions == original
        actions = original
        player = Agent()
        result = dict(summary=outcome["summaries"][name], matched=0, difference=None)
        for turn, packet, tools in rows:
            before = deepcopy(player)
            reply, _, event = decision(step, player, packet, tools)
            if reply != turn["action"]:
                assert event and event["baseline"] == turn["action"], (name, packet["frame"], reply)
                result["difference"] = dict(event, request=turn["request"])
                result["adverse"] = negatives(step, before, packet, tools, turn["action"])
                break
            assert event is None
            result["matched"] += 1
        # A new opening on the same instance must restore launch and release timing.
        for turn, packet, tools in rows[:3]:
            reply, choice, _ = decision(step, player, packet, tools)
            assert reply == turn["action"] and choice is None
        result["reset_replies"] = 3
        prefixes[name] = result
    assert any(row["difference"] for row in prefixes.values())
    parking = cameras.prior / "fresh-1"
    summary = cameras.live.read(parking / "summary.json", outcome["summaries"]["fresh-1"])
    rows = cameras.rows(parking, "parking", summary, R58)
    player = Agent()
    for turn, packet, tools in rows[:30]:
        reply, choice, _ = decision(step, player, packet, tools)
        assert reply == turn["action"] and choice is None
    return dict(player=pin, source=SOURCE, previous=R58, notturn=prefixes, parking_matched=30, passed=True)


def cohort(cameras, root, pin):
    from agent import Agent

    summary_pin = sha256((root / "summary.json").read_bytes()).hexdigest()
    summary = cameras.live.read(root / "summary.json", summary_pin)
    assert set(summary["games"]) in ({"notturn"}, {"notturn", "parking"})
    events, replayed = {}, {}
    for game in summary["games"]:
        player = Agent()
        rows = cameras.rows(root, game, summary, pin)
        events[game] = []
        for turn, packet, tools in rows:
            reply, _, event = decision(cameras.opening.step, player, packet, tools)
            assert reply == turn["action"], (game, packet["frame"], reply, turn)
            if event is not None:
                events[game].append(event)
        replayed[game] = len(rows)
    counts = {game: len(changes) for game, changes in events.items()}
    return dict(player=pin, summary=summary_pin, registration=summary["registration"],
                games=counts, events=events, replayed=replayed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve(), metavar=key.upper())
    cli.add_argument("pin", metavar="PIN")
    cli.add_argument("--cohort", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    cameras = Cameras(args)
    result = cohort(cameras, args.cohort, args.pin) if args.cohort else prior(cameras, args.pin)
    print(json.dumps(result, indent=2, allow_nan=False))
