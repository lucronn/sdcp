"""Regrade the original two arms and compare a third player on the release-aim panel."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from types import SimpleNamespace


capture = run_path(str(Path(__file__).with_name("capture.py")))
read, digest, ticks = (capture[k] for k in ("read", "digest", "ticks"))
ROLES, OLD, GAMES, DELAYS = (capture[k] for k in ("ROLES", "OLD", "GAMES", "DELAYS"))


def setup(args):
    # Load the original grader under its own directory so its imports bind to the pinned recorder.
    source = args.study / "live.py"
    assert digest(source) == "e77174fd9f5751b9d38175e45e77f2f8f15251cf609ecf7d998b3379c26aa190"
    prior = run_path(str(source))
    assert prior["PARENT"] == args.pins["r44"] and prior["REGISTRATION"] == args.panel["registration"]
    args.parent, args.candidate = args.r44, args.r46
    tools = prior["setup"](args)
    tools.players = {role: tools.judge.identity(getattr(args, role)) for role in ROLES}
    assert {role: player["notebook"] for role, player in tools.players.items()} == args.pins
    tools.prior = prior
    return tools


def server(args, tools, folder, role, card, frames, installed):
    player = tools.players[role]
    params = SimpleNamespace(benchmarks=args.benchmarks, source=args.source, kit=args.kit,
                             notebook=getattr(args, role), pin=args.pins[role])
    return tools.replay(params, tools.judge, folder, card, player, installed, frames)


def original(args, game, delay):
    reference, = (row for row in args.panel["ordinary"] + args.panel["delayed"]
                  if row["game"] == game and row["delay_ms"] == delay)
    source = args.study / "episodes" / game / str(delay)
    details = read(source / "capture.json", reference["capture"])
    assert details["game"] == game and details["delay_ms"] == delay
    assert details["archive"]["sha256"] == reference["archive"] and not details["invalid"]
    return source, details, reference


def restore(reader, path, meta, roles, dest):
    assert digest(path) == meta["sha256"] and path.stat().st_size == meta["bytes"]
    assert len(roles) == meta["roles"]
    assert reader.restore(path, roles, dest) == meta["pictures"]


def fresh(args, tools, root, output, seconds, delay, role):
    """Keep the new arm separate from the two original cameras. Pack into a staging directory."""
    if args.mode == "pack":
        source = args.output / "scratch" / str(seconds) / str(delay) / role
        assert read(source / "inputs.json") == capture["inputs"](args, seconds, delay, role)
        valid = read(source / "valid.json")
        invalid = []
        for i in range(1, valid["attempt"]):
            failure = read(source / f"{i}.failed.json")
            assert (failure["attempt"], failure["role"]) == (i, role)
            invalid.append(failure)
        folder = source / str(valid["attempt"])
        assert valid == dict(attempt=valid["attempt"], **capture["inspect"](args, folder, seconds, delay))
        tools.judge.installed(folder / "notebook", tools.players[role])
        path = root / "pictures.tar.xz"
        meta = tools.reader.pack({role: folder}, path)
    else:
        prior = read(output / "capture.json")
        invalid, meta = prior["invalid"], prior["archive"]
        path = output / "pictures.tar.xz"
    restore(tools.reader, path, meta, [role], root / "new")
    return root / "new" / role, meta, invalid


def finish(args, root, output, card):
    report = output / "capture.json"
    if args.mode == "check":
        assert read(report) == card, report
        return
    if card["archive"]:
        target = output / "pictures.tar.xz"
        if target.exists():
            assert digest(target) == card["archive"]["sha256"], target
        else:
            target.hardlink_to(root / "pictures.tar.xz")
    args.base["save"](report, card)


def verify(args, tools, game, delay):
    output = args.output / "episodes" / game / str(delay)
    source, prior, reference = original(args, game, delay)
    case = args.cases[game]
    packing = args.mode == "pack"
    if packing:
        output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output if packing else None) as tmp:
        root = Path(tmp)
        restore(tools.reader, source / "pictures.tar.xz", prior["archive"], prior["order"], root / "old")
        arms = {}
        for role, actor in OLD.items():
            folder = root / "old" / actor
            result = tools.prior["grade"](folder, case, tools.players[role], delay, tools)
            card, _, moves = result
            card["replay"] = server(args, tools, folder, role, card, moves, root / role)
            assert card == prior["players"][actor]
            arms[role] = result
        compare = tools.prior["comparison"]
        assert compare(arms["r44"], arms["r45"]) == prior["comparison"]
        if game == "mortar":
            folder, archive, invalid = fresh(args, tools, root, output, 60, delay, "r46")
            card, views, moves = tools.prior["grade"](folder, case, tools.players["r46"], delay, tools)
        else:
            folder, archive, invalid = root / "old" / OLD["r45"], None, []
            saved, views, moves = arms["r45"]
            card = dict(saved, notebook=args.pin, camera_notebook=saved["notebook"])
        # A different reply at any step in a reused camera invalidates the entire reuse.
        card["replay"] = server(args, tools, folder, "r46", card, moves, root / "r46")
        arms["r46"] = card, views, moves
        players = {role: item[0] for role, item in arms.items()}
        result = dict(game=game, seconds=60, seed=case["seed"], delay_ms=delay, issued=12,
                      delivery=ticks(60, delay)[3], registration=args.panel["registration"],
                      prior_capture=reference["capture"], prior_archive=prior["archive"], archive=archive,
                      players=players, invalid=invalid,
                      comparison={role: compare(arms[role], arms["r46"]) for role in OLD})
        finish(args, root, output, result)
    return result


def input_errors(failures):
    return sum(any(row.get("clock", {}).get(k) for k in ("refused", "agent_errors", "dropped")) for row in failures)


def summary(args, check=False):
    rows, totals = [], Counter()
    wins = {game: 0 for game in GAMES}
    for game in GAMES:
        for delay in DELAYS:
            output = args.output / "episodes" / game / str(delay)
            report = output / "capture.json"
            card = read(report)
            _, prior, ref = original(args, game, delay)
            assert card["prior_capture"] == ref["capture"] and card["prior_archive"] == prior["archive"]
            assert (card["game"], card["delay_ms"], card["delivery"]) == (game, delay, ticks(60, delay)[3])
            archive = None
            if game == "mortar":
                archive = digest(output / "pictures.tar.xz")
                assert card["archive"]["sha256"] == archive
            else:
                assert card["archive"] is None
                assert card["players"]["r46"]["replay"]["replies"] == prior["players"]["candidate"]["replay"]["replies"]
            points = {}
            for role, player in card["players"].items():
                assert player["notebook"] == player["replay"]["notebook"] == args.pins[role]
                assert player["ordered_requests"] == player["replay"]["ordered_requests"]
                assert player["steps"] == player["replay"]["matching"] == len(ticks(60, delay))
                assert player["receipts"] == player["steps"] - 1
                if role in OLD:
                    assert player == prior["players"][OLD[role]]
                points[role] = player["scores"]["60"]["points"]
                totals.update({k: player[k] for k in ("steps", "receipts", "pictures")})
                totals["replayed"] += player["replay"]["matching"]
            totals["invalid_attempts"] += len(card["invalid"])
            totals["attempts_with_input_errors"] += input_errors(card["invalid"])
            delta = points["r46"] - points["r44"]
            wins[game] += int(delta > 0)
            totals["wins"] += int(delta > 0)
            totals["ties"] += int(delta == 0)
            totals["losses"] += int(delta < 0)
            rows.append(dict(game=game, delay_ms=delay, delivery=card["delivery"], points=points, delta=delta,
                             delta_vs_r45=points["r46"] - points["r45"], capture=digest(report),
                             archive=archive, prior_archive=ref["archive"]))
    ordinary = [row for row in rows if not row["delay_ms"]]
    delayed = [row for row in rows if row["delay_ms"]]
    assert totals["steps"] == totals["replayed"] == 8910 and totals["receipts"] == 8880
    passed = (totals["wins"] >= 6 and min(wins.values()) >= 2 and totals["losses"] <= 2
              and all(row["delta"] >= 0 for row in ordinary) and not totals["attempts_with_input_errors"])
    result = dict(players=args.pins, previous=capture["PANEL"], ordinary=ordinary, delayed=delayed,
                  totals=dict(totals), wins_by_game=wins, panel_passed=passed)
    path = args.output / "episodes/summary.json"
    if check:
        assert read(path) == result
    else:
        args.base["save"](path, result)
    return result


def main(args):
    if args.mode != "summary":
        tools = setup(args)
        if args.game:
            return verify(args, tools, args.game, args.delay)
        for game in GAMES:
            for delay in DELAYS:
                verify(args, tools, game, delay)
    return summary(args, args.mode == "check")


if __name__ == "__main__":
    print(json.dumps(main(capture["arguments"]("short")), indent=2, allow_nan=False))
