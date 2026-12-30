"""Archive, regrade and replay registered pairs of written-control cameras."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace


capture = run_path(str(Path(__file__).with_name("capture.py")))
read, save, digest, ROLES = (capture[k] for k in ("read", "save", "digest", "ROLES"))
HELPERS = {
    "round-entry/one-key/evidence.py": "05c4caa3bdf890d52564d66c88b1adb2e8eac4270fb3c513acb19974a921c5c3",
    "round-entry/rematches/cameras.py": "d7dadbfe2727be9cdac9cb595fa70410bbfd6926370d8e5b6674f3e274c4f3b5",
    "round-entry/tour/recordings.py": "e1da1093f49c80748f70e6f314a561a41f5213b36799a2a84cba841ac3a9e035",
    "independent-circuit/archive.py": "81c852bd4e42055f27614101bc92168674b25672828c63a3365d8b0eca9d0a78",
    "round-entry/sampled-history/duration.py": "50580123050a018e5c6e5cc0401fdaf2c6d78b1d8dc54f0834218865dfa95fcf",
    "round-entry/round-instructions/play.py": "da181c194d0f12b1e5bcbc17ed3db485dfd9a4f40064ffd8acfdb6279c1fbaa9",
    "round-entry/round-instructions/panel.py": "d93820a12b440331fde59bc119661ed1ea23396091d125faa6bf6f13bc6a6d9a",
}


def helpers(args):
    for name, pin in HELPERS.items():
        assert digest(args.benchmarks / name) == pin, name
    rounds = args.benchmarks / "round-entry"
    archive = run_path(str(rounds / "one-key/evidence.py"))
    practice = run_path(str(rounds / "round-instructions/play.py"))
    duration = run_path(str(rounds / "sampled-history/duration.py"))
    return SimpleNamespace(reader=archive["Recordings"](args.benchmarks), replay=duration["replay"],
                           comparison=practice["comparison"])


def original(args, game, role, player):
    source = args.out / "scratch" / game / role
    assert read(source / "inputs.json") == capture["inputs"](args, game, role)
    valid = read(source / "valid.json")
    attempt = valid["attempt"]
    assert type(attempt) is int and attempt > 0
    invalid = []
    for number in range(1, attempt):
        report = read(source / f"{number}.failed.json")
        assert report == capture["failure"](source / str(number), number, role, report["reason"], args.judge)
        invalid.append(report)
    assert not any(int(path.name.split(".")[0]) > attempt for path in source.glob("[0-9]*"))
    assert not (source / f"{attempt}.failed.json").exists()
    folder = source / str(attempt)
    args.judge.installed(folder / "notebook", player)
    return folder, valid["recorded"], invalid


def grade(args, tools, game, role, player, folder, installed, recorded, archive):
    from counter import best

    case = args.cases[game]
    card, views, _ = args.judge.measure(folder, case, role, player)
    steps = case["seconds"] * 5 - 1
    assert card["steps"] == steps and card["receipts"] == steps - 1
    assert card["pictures"] == 4 * steps and card["distinct"] == archive["pictures"]
    assert all(not json.loads(line)["history"] for line in (folder / "camera-requests.jsonl").read_bytes().splitlines())
    if args.mode == "pack":
        assert card == recorded, "Restored evidence differs from original measurement"
    if case["seconds"] == 600:
        # Match the final observable frame in a separate one-minute run.
        checkpoint = [args.judge.read_score((folder / "pictures" / (key + ".jpg")).read_bytes())
                      for key in views[:60 * 20 - 4]]
        card["scores"]["60"] = best(checkpoint)
    if args.mode == "check":
        assert card == recorded, "Regraded camera differs from published measurement"
    runtime = SimpleNamespace(benchmarks=args.benchmarks, source=args.source, kit=args.kit,
                              notebook=args.books[role], pin=args.pins[role])
    replay = tools.replay(runtime, args.judge, folder, card, player, installed)
    return card, replay


def verify(args, tools, game, role):
    packing = args.mode == "pack"
    output = args.out / "episodes" / game
    report, archive = output / (role + ".json"), output / (role + ".tar.xz")
    player = capture["identity"](args, role)
    if packing:
        output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output if packing else None) as tmp:
        root = Path(tmp)
        if packing:
            folder, recorded, invalid = original(args, game, role, player)
            path = root / "camera.tar.xz"
            meta = tools.reader.pack({role: folder}, path)
        else:
            previous = read(report)
            recorded, invalid, meta = (previous[key] for key in ("recorded", "invalid", "archive"))
            path = archive
        assert meta["roles"] == 1 and meta["bytes"] == path.stat().st_size and meta["sha256"] == digest(path)
        assert tools.reader.restore(path, [role], root / "camera") == meta["pictures"]
        card, replay = grade(args, tools, game, role, player, root / "camera" / role,
                             root / "notebook", recorded, meta)
        result = dict(**capture["inputs"](args, game, role), archive=meta, recorded=card,
                      replay=replay, invalid=invalid)
        if packing:
            if archive.exists():
                assert digest(archive) == meta["sha256"], archive
            else:
                archive.hardlink_to(path)
            save(report, result)
        else:
            assert previous == result, report
        return result


def ledger(reader, path, role, card):
    """Read just the authenticated turns and picture hashes for the matched-prefix calculation."""
    with tarfile.open(reader.regular(path), "r:xz") as archive:
        for name in reader.files:
            data = reader.take(archive, f"{role}/{name}")
            assert sha256(data).hexdigest() == card["evidence"][name]
            if name == "turns.jsonl":
                moves = [[row["tool"], row["params"]] for row in map(json.loads, data.splitlines())]
            elif name == "pictures.json":
                views = [key for row in json.loads(data) for _, key in row["recent"]]
    assert len(views) == card["pictures"] and len(moves) == card["steps"]
    return card, views, moves


def summarize_game(args, tools, game, totals):
    case = args.cases[game]
    order = case["order"]
    assert sorted(order) == sorted(ROLES)
    arms, live = {}, {}
    output = args.out / "episodes" / game
    for role in order:
        report = output / (role + ".json")
        result = read(report)
        assert all(result[k] == value for k, value in capture["inputs"](args, game, role).items())
        card, replay = result["recorded"], result["replay"]
        assert card["notebook"] == replay["notebook"] == args.pins[role]
        assert card["steps"] == replay["matching"] == case["seconds"] * 5 - 1
        assert card["ordered_requests"] == replay["ordered_requests"]
        assert card["receipts"] == card["steps"] - 1 and card["pictures"] == card["steps"] * 4
        archive = output / (role + ".tar.xz")
        assert digest(archive) == result["archive"]["sha256"]
        arms[role] = ledger(tools.reader, archive, role, card)
        totals.update({key: card[key] for key in ("steps", "receipts", "pictures")})
        totals["replayed"] += replay["matching"]
        totals["minutes"] += case["seconds"] // 60
        totals["invalid_attempts"] += len(result["invalid"])
        for number, failure in enumerate(result["invalid"], 1):
            assert failure["attempt"] == number and failure["role"] == role
            clock = failure.get("clock", {})
            totals["attempts_with_input_errors"] += int(any(clock.get(k) for k in ("agent_errors", "refused", "dropped")))
        scores = {str(s): card["scores"][str(s)]["points"] for s in sorted({60, case["seconds"]})}
        live[role] = dict(report=digest(report), archive=result["archive"], invalid=result["invalid"],
                          steps=card["steps"], receipts=card["receipts"], calls=card["calls"],
                          relay_ms=card["relay_ms"], points=scores)
    comparison = tools.comparison(arms["parent"], arms["candidate"])
    delta = {s: points - live["parent"]["points"][s] for s, points in live["candidate"]["points"].items()}
    return dict(group=case["group"], seconds=case["seconds"], seed=case["seed"], order=order,
                live=live, comparison=comparison, candidate_minus_parent=delta)


def summary(args, tools):
    games = {}
    totals = Counter(attempts_with_input_errors=0)
    outcomes = {key: dict(wins=0, ties=0, losses=0) for key in ("known", "fresh")}
    for name in args.registration["names"]:
        row = summarize_game(args, tools, name, totals)
        games[name] = row
        seconds = row["seconds"]
        group = args.cases[name]["exposure"]
        assert seconds == {"fresh": 600, "known": 60}[group] and name in args.registration[group]
        difference = row["candidate_minus_parent"][str(seconds)]
        outcomes[group]["wins" if difference > 0 else "losses" if difference < 0 else "ties"] += 1
    assert len(games) == 6 and totals["minutes"] == 48
    assert totals["steps"] == totals["replayed"] == 14388 and totals["receipts"] == 14376
    targets = args.freeze["targets"]
    passed = all(row["wins"] >= targets[key + "_minimum_wins"] and row["losses"] <= targets[key + "_maximum_losses"]
                 for key, row in outcomes.items()) and totals["attempts_with_input_errors"] == targets["invalid_inputs"]
    result = dict(registration=digest(args.out / "registration.json"), freeze=digest(args.out / "freeze.json"),
                  players=args.pins, games=games, totals=dict(totals), outcomes=outcomes, panel_passed=passed)
    report = args.out / "episodes/summary.json"
    if args.mode == "check":
        assert result == read(report), report
    else:
        save(report, result)
    return result


def main(args):
    tools = helpers(args)
    if args.game:
        return verify(args, tools, args.game, args.role)
    if args.mode != "summary":
        for name in args.registration["names"]:
            for role in args.cases[name]["order"]:
                verify(args, tools, name, role)
    return summary(args, tools)


if __name__ == "__main__":
    print(json.dumps(main(capture["panel"]["arguments"]("live")), indent=2, allow_nan=False))
