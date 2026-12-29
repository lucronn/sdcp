"""Grade the frozen warehouse pairs or replay one notebook on archived requests."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


ROLES = ("parent", "trial")
EARLIER = ("original", "goal1", "goal2", "goal3", "goal4", "goal5", "goal6",
           "combined1", "combined2", "numbers1", "numbers2")
UNSEEN = ("unseen1", "unseen2", "unseen3", "unseen4")
COMPARE = "rewritten-objectives/compare.py"
REPLAY = "board-starts/replay.py"
PINS = {
    COMPARE: "2877ae340002574e7b7d74a45ce0d8526b64fb3843a0047a3f5c1b2413e0e98b",
    REPLAY: "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
    "board-starts/play.py": "b29c212f9b0f4724fe3083c1feebd4308dd63af554d97a0d3306a50d526a1d10",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def registration(args):
    data = (args.lab / "freeze.json").read_bytes()
    if sha256(data).hexdigest() != args.freeze:
        raise ValueError("Registration differs from the pre-play hash")
    plan = json.loads(data)
    assert set(plan["notebooks"]) == set(ROLES)
    assert len({plan["pilot"], *plan["notebooks"].values()}) == 3
    assert tuple(plan["cases"]) == EARLIER + UNSEEN
    for index, (name, case) in enumerate(plan["cases"].items()):
        assert case["game"] == "board-1" and case["key"] == "Space" and case["seconds"] == 20, name
        assert case["seed"] == 3514915120 and case["viewport"] == [960, 800], name
        assert case["order"] == list(ROLES if index % 2 == 0 else reversed(ROLES)), name
    assert set(plan["sdk"]) == {"gga/protocol.py", "kaggle_evaluation/core/relay.py"}
    for root, pins in ((args.kit, plan["sdk"]), (args.benchmarks, PINS)):
        for path, pin in pins.items():
            assert digest(root / path) == pin, path
    return plan


def action_hash(actions):
    return sha256(json.dumps(actions, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def measure(folder, case, notebook, benchmarks, verify, tools):
    starts, turns, grid, reveal = tools
    images, actions, applied, pending = [], [], {}, []

    def observe(path, steps):
        for turn in turns(path, steps):
            row, _, packet, _, _ = turn
            images.extend(sha256(data).hexdigest() for _, data in packet["frames"])
            if actions and actions[-1][1] == "press_key":
                applied[packet["last_action"]["run_frame"]] = actions[-1][2]
            actions.append([row["frame"], row["tool"], row["params"]])
            held = packet["held"]
            if row["tool"] != "skip" and (packet["program_left_s"] or held["keys"] or held["buttons"]):
                pending.append(row["frame"])
            yield turn

    card = verify(folder, "walk", case, notebook, benchmarks, starts, observe, grid, reveal)
    assert (card["steps"], card["pictures"], card["receipts"]) == (99, 396, 98), folder.name
    return card, images, actions, applied, pending


def compare(name, images, actions, applied, pending):
    first = next((a[0] for a, b in zip(*actions.values(), strict=True) if a != b), None)
    # Identical key requests can be applied on different organizer ticks.
    left, right = applied["parent"], applied["trial"]
    delivered = next((t for t in sorted(left.keys() | right.keys()) if left.get(t) != right.get(t)), None)
    prefix = min(first or 396, delivered or 396)
    if images["parent"][:prefix] != images["trial"][:prefix]:
        raise ValueError(f"{name} pictures differ before the first changed request or applied key")
    return dict(first_difference=first, first_application_difference=delivered, matched_pictures=prefix,
                ordered_actions={k: action_hash(v) for k, v in actions.items()}, inputs_while_pending=pending)


def grade(args, plan):
    sys.path.insert(0, str(args.kit))
    referee = run_path(str(args.benchmarks / COMPARE))
    tools = referee["readers"](args.benchmarks)
    games, comparisons = {}, {}
    for name, case in plan["cases"].items():
        pair = games[name] = {}
        images, actions, applied, pending = {}, {}, {}, {}
        for role in ROLES:
            folder = args.lab / "pairs" / f"{name}-{role}"
            print(folder.name, flush=True)
            result = measure(folder, case, plan["notebooks"][role], args.benchmarks, referee["verify"], tools)
            pair[role], images[role], actions[role], applied[role], pending[role] = result
        comparisons[name] = compare(name, images, actions, applied, pending)

    cards = [card for pair in games.values() for card in pair.values()]
    for key in ("first", "browser", "agent"):
        assert len({card[key] for card in cards}) == 1, key
    assert len({c["outcome"]["opening"] for c in cards if c["outcome"]}) <= 1, "Different boards"
    totals = {k: sum(c[k] for c in cards) for k in ("steps", "pictures", "receipts")}
    completed, wins = {}, {}
    for role in ROLES:
        times = {name: pair[role]["outcome"]["win"]["seconds"]
                 for name, pair in games.items() if pair[role]["target_met"]}
        completed[role] = times
        wins[role] = dict(earlier=len(times.keys() & EARLIER), unseen=len(times.keys() & UNSEEN), total=len(times))
    before, after = completed["parent"], completed["trial"]
    gained = [name for name in after if name not in before]
    lost = [name for name in before if name not in after]
    gates = dict(original="original" in after, earlier=wins["trial"]["earlier"] >= 8,
                 unseen=wins["trial"]["unseen"] >= 3, retained=not lost,
                 waited=not any(c["inputs_while_pending"]["trial"] for c in comparisons.values()))
    return dict(games=games, comparisons=comparisons, totals=totals, wins=wins, completion_s=completed,
                gained=gained, lost=lost, gates=gates, passed=all(gates.values()))


def replay_game(folder, case, recorded, agent, board, camera, replay):
    practice, _ = board["clock"](folder, case, recorded)
    assert not any(practice["missed_reply_clocks"].values()), folder.name
    actions, times = [], []

    def timed(*args):
        previous = None
        for turn in camera(*args):
            row, _, packet, _, _ = turn
            board["receipt"](packet, previous)
            assert 0 <= row["relay_ms"] < 200, (folder.name, row["frame"], row["relay_ms"])
            actions.append([row["frame"], row["tool"], row["params"]])
            previous = row
            # Time the decision and SDK validation after wire reconstruction.
            start = perf_counter_ns()
            yield turn
            times.append((perf_counter_ns() - start) / 1e6)

    game = replay(folder, case, recorded, agent, timed)
    assert len(times) == game["matching_actions"] == 99, folder.name
    game.update(ordered_actions=action_hash(actions), longest_replay_ms=max(times),
                late_frames=[4 * i for i, ms in enumerate(times, 1) if ms >= 200])
    return game


def replay(args, plan):
    role = args.role
    source = "parent" if role == "pilot" else role
    recorded = plan["notebooks"][source]
    notebook = plan["pilot"] if role == "pilot" else recorded
    assert digest(args.book) == notebook, "Wrong notebook for replay role"
    benchmarks, stage = args.benchmarks, Path.cwd()
    initial_path = sys.path.copy()
    sys.path.insert(0, str(args.kit))
    board, *_ = run_path(str(benchmarks / COMPARE))["readers"](benchmarks)
    helpers = run_path(str(benchmarks / REPLAY))
    for path, pin in helpers["READERS"].items():
        assert digest(benchmarks / path) == pin, path
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](args.book, benchmarks / helpers["CELLS"], stage)
    sys.path[:] = [str(stage), str(args.kit), *initial_path]
    cells = json.loads(args.book.read_bytes())["cells"]
    code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert digest(args.book) == notebook and len(modules) == 34 and len(native) == 8
    camera = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    games = {}
    for name, case in plan["cases"].items():
        folder = args.lab / "pairs" / f"{name}-{source}"
        games[name] = replay_game(folder, case, recorded, modules["agent.py"], board, camera, helpers["replay"])
    loaded = receipts["loaded_files"](stage, modules, args.kit)
    assert {"agent.py", "crate_puzzle.py"} <= loaded.keys()
    keys = ("calls", "matching_actions", "verified_pictures", "receipts")
    totals = {k: sum(g[k] for g in games.values()) for k in keys}
    late = sum(len(g["late_frames"]) for g in games.values())
    return dict(role=role, notebook=notebook, recorded_role=source, recorded_notebook=recorded,
                modules=modules, native=native, loaded=sorted(loaded), games=games, **totals,
                over_200ms=late, passed=late == 0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("grade", "replay"):
        parser = commands.add_parser(name)
        for field in ("lab", "benchmarks", "kit", "output"):
            parser.add_argument(field, type=lambda value: Path(value).resolve())
        parser.add_argument("--freeze", required=True)
        if name == "replay":
            parser.add_argument("--role", required=True, choices=(*ROLES, "pilot"))
            parser.add_argument("--book", required=True, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    plan = registration(args)
    if args.command == "grade":
        report = grade(args, plan)
        print(report["wins"], report["gates"])
    else:
        with TemporaryDirectory() as stage, chdir(stage):
            report = replay(args, plan)
        print(args.role, report["matching_actions"], "matched,", report["over_200ms"], "late")
    with args.output.open("x") as output:
        print(json.dumps(dict(freeze_sha256=args.freeze, **report), indent=2, allow_nan=False), file=output)
    sys.exit(0 if report["passed"] else 1)
