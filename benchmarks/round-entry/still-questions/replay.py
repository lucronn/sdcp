"""Check installed agent actions across consecutive games with original organizer requests."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "first-round"
library = run_path(str(PRIOR / "replay.py"))
digest, pinned, read = (library[k] for k in ("digest", "pinned", "read"))


def sessions(summary, lock, role, extended):
    """Run the registered games first. Use older cameras only to check state carryover."""
    for name in summary["names"]:
        folder = HERE / "episodes/games" / name
        card = pinned(folder / "capture.json", summary["games"][name]["capture"])
        assert card["registration"] == summary["registration"]
        assert card["players"][role]["notebook"] == summary["players"][role]
        yield name, folder, card, role, True
    if not extended:
        return
    prior = pinned(PRIOR / "episodes/summary.json", lock["previous_summary"])
    for name in prior["known"]:
        folder = PRIOR / "episodes/games" / name
        card = pinned(folder / "capture.json", prior["games"][name]["capture"])
        yield name, folder, card, "candidate", False
    inputs = run_path(str(HERE.parent / "press-forecast/observations.py"))
    train, test = inputs["partitions"](HERE.parent)
    roles = {"one-key": "r28", "score-feedback": "r29", "paired-controls/transfer": "r31",
             "restart-phrases/transfer": "r33"}
    for name, (folder, pin, case) in sorted({**train, **test}.items()):
        selected = roles[folder.parents[1].relative_to(HERE.parent).as_posix()]
        assert case["game"] == name
        yield name, folder, pinned(folder / "result.json", pin), selected, False


def play(player, fields, catalog):
    from gga.protocol import Observation, ToolSpec, validate

    obs = Observation(**deepcopy(fields))
    action = player.step(obs, [ToolSpec(**t) for t in deepcopy(catalog)])
    validate(action.tool, action.params, obs.info["width"], obs.info["height"])
    assert not (action.meta or {}).get("error")
    return action.tool, action.params


def compare(args, persistent, directory, recorded, live):
    from agent import Agent

    library["opening"]["panel"]["verify_files"](directory, recorded["evidence"])
    fresh = Agent()
    wires, replies = sha256(), sha256()
    first_difference = None
    presses = []
    active_skips = 0
    for i, (row, context, packet, tools, _) in enumerate(library["requests"](args, directory, recorded), 1):
        frame = packet["frame"]
        assert frame == 4 * i and packet["elapsed_s"] == i / 5
        assert not {"game", "title", "game_id", "genre"}.intersection(packet["info"])
        wires.update(bytes.fromhex(context["wire_sha256"]))
        action = play(persistent, packet, tools)
        assert action == play(fresh, packet, tools), (directory.name, frame)
        replies.update(json.dumps(action, sort_keys=True).encode() + b"\n")
        if first_difference is None and action != (row["tool"], row["params"]):
            first_difference = frame
        if live:
            assert first_difference is None, frame
            if packet["held"]["keys"] or packet["held"]["buttons"] or packet["program_left_s"]:
                assert action == ("skip", {})
                active_skips += 1
            if action[0] == "press_key":
                presses.append([frame, action[1].get("hold_ms", 100)])
    assert i == recorded["steps"] == 299 and wires.hexdigest() == recorded["ordered_requests"]
    result = dict(requests=i, inputs=wires.hexdigest(), replies=replies.hexdigest(),
                  first_difference_from_recorded_frame=first_difference, live=live)
    if live:
        result.update(presses=presses, active_skips=active_skips)
    return result


def check(args):
    summary = read(HERE / "episodes/summary.json")
    plan = pinned(HERE / "registration.json", summary["registration"])
    lock = pinned(HERE / "freeze.json", plan["freeze"])
    assert plan["names"] == summary["names"] == ["count", "dmissile"]
    args.pin = summary["players"][args.role]
    assert library["opening"]["installed"](args) == lock["players"][args.role]
    from agent import Agent
    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    player = Agent()
    games = {}
    for name, folder, card, role, live in sessions(summary, lock, args.role, args.extended):
        assert name == card["game"] and name not in games
        path = folder / "pictures.tar.xz"
        assert digest(path) == card["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(path, card["order"], root) == card["archive"]["pictures"]
            games[name] = compare(args, player, root / role, card["players"][role], live)
            games[name]["recorded_role"] = role
    assert len(games) == (32 if args.extended else 2)
    return dict(notebook=args.pin, registration=summary["registration"], role=args.role,
                live_matches=sum(g["requests"] for g in games.values() if g["live"]),
                matches_fresh_instances=sum(g["requests"] for g in games.values()), games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("role", choices=("parent", "candidate"))
    cli.add_argument("--extended", action="store_true", help="Check 30 additional recorded histories for carryover")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(args), indent=2))
