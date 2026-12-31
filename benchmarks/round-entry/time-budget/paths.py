"""Check if the new build would make the same moves on the previous scoring recordings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"
RESULT = "250a110b65a4cd1bfe6af57db55428801dac576dd2290d0905a023bf3feb0130"


def check(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    from action_receipt import applied
    from agent import Agent
    from gga.protocol import ToolSpec

    read = cameras.live.read
    root = rounds / "round-clock"
    result = read(root / "outcome.json", RESULT)
    summary = read(root / "summary.json", result["summary"])
    plan = read(root / "registration.json", summary["registration"])
    assert summary["players"] == plan["players"]
    data = SimpleNamespace(out=root, cases=plan["games"])
    traces = {}
    for game, row in summary["games"].items():
        # Resolve ties in favor of the selected parent. Omit games with no scoring path.
        arm = max(("parent", "candidate"), key=lambda key: row["live"][key]["points"]["60"])
        live = row["live"][arm]
        score = live["points"]["60"]
        if not score:
            continue
        folder = root / "episodes" / game
        report = read(folder / (arm + ".json"), live["report"])
        assert report["role"] == arm and report["game"] == game
        assert report["registration"] == summary["registration"]
        assert report["notebook"] == plan["players"][arm]
        assert cameras.live.digest(folder / (arm + ".tar.xz")) == live["archive"]["sha256"]
        cameras.compare.GAME = game
        stream = cameras.compare.recording(data, arm, report, cameras.reader,
                                            cameras.camera.camera_turns, cameras.opening)
        player = Agent()
        matched = 0
        previous = first = None
        for i, (turn, packet, catalog) in enumerate(stream, 1):
            frame = packet["frame"]
            assert frame == 4 * i
            if previous:
                assert applied(packet["last_action"], previous[0], frame - 4, frame)
            else:
                assert packet["last_action"] == {}
            previous = turn["action"]
            if first is not None:
                continue
            tools = [ToolSpec(**tool) for tool in catalog]
            reply = cameras.opening.step(player, (packet, tools), packet["info"]["controls"])
            if reply == previous:
                matched += 1
            else:
                first = dict(frame=frame, recorded=previous, proposed=reply)
        assert i == 299
        traces[game] = dict(role=arm, recorded_score=score, matched_prefix=matched, first_difference=first)
    assert len(traces) == 5
    return dict(player=args.pin, source=RESULT, post_trial=True, traces=traces)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(check(parser.parse_args()), indent=2, allow_nan=False))
