"""Check the installed reader, recorded action prefixes and resets across all 32 archived minutes."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PREVIOUS = "3e3673a6ac3d1632c6c6a3abf45255c62364fd85618c8c6bd964e5f420c0a31a"
PRIOR_CHECKS = "393135c307ed7006578a183337cbc5b2b4ec68f326e805d67747d56754171f05"


def controls(args, study, replay, pins):
    expected = {key: replay["pinned"](study / key, pin) for key, pin in pins.items()}
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "opening.json"
        run([sys.executable, "-I", "-B", study.parent / "first-round/test_play.py",
             args.benchmarks, args.kit, args.build, output, args.pin], check=True, stdout=-1)
        opened = replay["read"](output)
    gestures = run_path(str(study / "gestures.py"))["compare"](args)
    counters = run_path(str(study / "test_counter.py"))["test"](args)
    for key, result in (("retained.json", opened), ("gestures-candidate.json", gestures), ("counter.json", counters)):
        assert json.loads(json.dumps(result)) == expected[key] | {"player": args.pin}, key
    old = expected["puzzles-candidate.json"]
    args.seed = old["seed"]
    deck = run_path(str(study / "puzzles.py"))["check"](args)
    assert deck["deck"] == old["deck"]
    singles = incomplete = 0
    for before, after in zip(old["trials"], deck["trials"], strict=True):
        assert before["valid"] == json.loads(json.dumps(after["valid"]))
        singles += after["valid"]["outcome"] == "correct"
        # Adjacent examples have a combined count. boards.py evaluates these separately.
        if before["layout"]["defect"] != "two examples":
            assert before["control"] == json.loads(json.dumps(after["control"]))
            incomplete += after["control"]["outcome"] == "withheld"
    assert singles == 32 and incomplete == 24
    return dict(openings=opened["retained"], checks=sum(map(len, opened["checks"].values())),
                launch=gestures["launch_taps"], fire=gestures["fire_taps"], conflicts=gestures["conflicts_skipped"],
                disruptions=len(counters["disruptions"]), singles=singles, incomplete=incomplete,
                combined_regraded_separately=8, deck=deck["deck"])


def main(args):
    rounds = args.benchmarks / "round-entry"
    study = rounds / "still-questions"
    replay = run_path(str(study / "replay.py"))
    checks = rounds / "late-skip/unchanged.py"
    assert replay["digest"](checks) == PRIOR_CHECKS
    pins = run_path(str(checks))["PINS"]
    old = replay["pinned"](checks.with_suffix(".json"), PREVIOUS)
    summary = replay["pinned"](study / "episodes/summary.json", pins["episodes/summary.json"])
    plan = replay["pinned"](study / "registration.json", summary["registration"])
    freeze = replay["pinned"](study / "freeze.json", plan["freeze"])
    replay["library"]["opening"]["installed"](args)
    from agent import Agent
    from evidence import Recordings

    retained = controls(args, study, replay, pins)
    reader, persistent = Recordings(args.benchmarks), Agent()
    games = {}
    for name, folder, card, role, _ in replay["sessions"](summary, freeze, "candidate", True):
        archive = folder / "pictures.tar.xz"
        assert replay["digest"](archive) == card["archive"]["sha256"]
        previous = old["games"][name]
        assert name not in games and name == card["game"] and previous["recorded_role"] == role
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, card["order"], root) == card["archive"]["pictures"]
            # The reset test can continue on fixed packets after the action prefix ends.
            row = replay["compare"](args, persistent, root / role, card["players"][role], False)
        assert previous["inputs"] == row["inputs"]
        first = row["first_difference_from_recorded_frame"]
        row["matched_prefix"] = row["requests"] if first is None else first // 4 - 1
        row["matches_previous_replies"] = previous["replies"] == row["replies"]
        if name not in ("count", "dmissile"):
            assert row["matches_previous_replies"] and first == previous["first_difference_from_recorded_frame"], name
        games[name] = row
    total = sum(g["requests"] for g in games.values())
    assert len(games) == 32 and total == 9568
    return dict(notebook=args.pin, previous=old["notebook"], controls=retained, matches_fresh=total,
                resets=len(games)-1, changed=[g for g in games if not games[g]["matches_previous_replies"]],
                games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for k in ("benchmarks", "kit", "build"):
        cli.add_argument(k, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(main(cli.parse_args()), indent=2, allow_nan=False))
