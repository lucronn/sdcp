"""Cross two recorded panels with 18 timed objectives and replay five scoring paths."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"
OUTCOMES = {
    "short-press": "3eb42da1f753d0ced1c3eb88d005861abe891093e5b561f805f75c3e4b1b8e46",
    "round-permission": "d5566827f18482ab930a2e0b755af6b280f6a29ce43004413be19df2881a6ea0",
    "opening-player": "bed9a730652664cfd94cfa0d3017e6304c6cbab6798b720f5164b2f1d1f10a19",
    "round-clock": "250a110b65a4cd1bfe6af57db55428801dac576dd2290d0905a023bf3feb0130",
    "time-budget": "120f76411bd21759bc3c1fb3a3f428a9210e8ed4cce4d7dc8d00b44ece25fcf6",
}
PATHS = {
    "short-press": {"divarr": "candidate", "rwheel": "candidate", "notturn": "candidate"},
    "round-permission": {"twhols": "candidate", "notturn": "parent"},
}
STANDARD = "Space is the only button. Press Space to start or retry after game over."


def evidence(read, folder):
    outcome = read(folder / "outcome.json", OUTCOMES[folder.name])
    lock = read(folder / "freeze.json", outcome["freeze"])
    summary = read(folder / "summary.json", outcome["summary"])
    assert lock["players"] == summary["players"] and summary["freeze"] == outcome["freeze"]
    return lock, summary


def openings(opening, packet, tools, controls, goals):
    from agent import Agent

    actions, starts = [], []
    for description in [packet["info"]["description"], *goals]:
        info = dict(packet["info"], controls=controls, description=description)
        action = opening.step(Agent(), (packet, tools), controls, info=info)
        duration = opening.physical(action)
        assert duration in (0, 100), action
        actions.append(action)
        starts.append(duration == 100)
    return dict(untimed=starts[0], timed=starts[1:], untimed_action=actions[0], timed_actions=actions[1:])


def recording(cameras, folder, summary, plan, game, role):
    """Read either arm, including the original start-only control on the parent arm."""
    from action_receipt import applied
    from gga.protocol import ToolSpec

    case = plan["games"][game]
    arm = summary["games"][game]["live"][role]
    episode = folder / "episodes" / game
    report = cameras.live.read(episode / f"{role}.json", arm["report"])
    card = report["recorded"]
    assert report["game"] == game == case["game"] and report["role"] == role
    assert report["registration"] == summary["registration"]
    assert report["seed"] == card["seed"] == case["seed"]
    assert report["notebook"] == card["notebook"] == plan["players"][role]
    assert card["steps"] == 299 and card["receipts"] == 298 and card["pictures"] == 1196
    assert report["archive"] == arm["archive"]
    assert cameras.live.digest(episode / f"{role}.tar.xz") == arm["archive"]["sha256"]
    cameras.compare.GAME = game
    data = SimpleNamespace(out=folder, cases=plan["games"])
    stream = cameras.compare.recording(data, role, report, cameras.reader,
                                       cameras.camera.camera_turns, cameras.opening)
    rows = []
    # Exhaust the stream to check every request hash even if the first decision differs.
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


def replay(step, rows, game, role, score):
    from agent import Agent

    assert score > 0
    player = Agent()
    result = dict(role=role, recorded_score=score, matched_prefix=0, first_difference=None)
    if game == "notturn":
        result["frame12"] = dict(frame=12, recorded=rows[2][0]["action"], proposed=None)
    for turn, packet, tools in rows:
        action = step(player, (packet, tools), packet["info"]["controls"])
        frame = packet["frame"]
        if game == "notturn" and frame == 12:
            result["frame12"]["proposed"] = action
        if action != turn["action"]:
            result["first_difference"] = dict(frame=frame, recorded=turn["action"], proposed=action)
            break
        result["matched_prefix"] += 1
    return result


def check(args):
    root = args.benchmarks / "round-entry"
    helper = root / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    read = cameras.live.read
    goals = []
    for name in ("opening-player", "round-clock", "time-budget"):
        folder = root / name
        lock, _ = evidence(read, folder)
        goals.extend(read(folder / "challenges.json", lock["challenges"]))
    assert len(set(goals)) == len(goals) == 18

    observations, traces = [], {}
    for panel, paths in PATHS.items():
        folder = root / panel
        _, summary = evidence(read, folder)
        plan = read(folder / "registration.json", summary["registration"])
        assert summary["players"] == plan["players"] and summary["freeze"] == plan["freeze"]
        assert summary["games"].keys() == plan["games"].keys()
        for game, record in summary["games"].items():
            rows = recording(cameras, folder, summary, plan, game, "candidate")
            _, packet, tools = rows[0]
            heading, legend = packet["info"]["controls"].split("\n", 1)
            recorded = openings(cameras.opening, packet, tools, packet["info"]["controls"], goals)
            standard = openings(cameras.opening, packet, tools, STANDARD + "\n" + legend, goals)
            observations.append(dict(panel=panel, game=game, heading=heading, legend=legend,
                                     recorded=recorded, standard=standard))
            if game in paths:
                role = paths[game]
                if role == "parent":
                    rows = recording(cameras, folder, summary, plan, game, role)
                score = record["live"][role]["points"]["60"]
                traces[f"{panel}/{game}"] = replay(cameras.opening.step, rows, game, role, score)
    assert len(observations) == 12 and len(traces) == 5
    return dict(player=args.pin, source=OUTCOMES, helper=CAMERAS, goals=goals, standard=STANDARD,
                rows=observations, traces=traces)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
