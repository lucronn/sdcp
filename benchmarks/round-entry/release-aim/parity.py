"""Verify release aiming against the fixed R44 replies and all reachable delay trials."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from runpy import run_path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory


CONTROL = "c0eba70f69e8e5c5ec85eb878c41c87b59e89444ae79cbfb94b5aa3c27860782"
PARITY = "7ddbbab421cc787134bf9e1e27545b1fdd79ae98888be44924518e1c691f715a"
TITLE = "ab2025e6255365dbcbc875cd5f20015bbb786c72854436a99a663a92c40e32b0"
AIM = {"mortar": 20, "throwm": 20}


def camera(args):
    prior = args.benchmarks / "round-entry/returning-title/parity.py"
    return run_path(str(prior))["load_camera"](args)


def histories(args, previous, changes):
    rounds, replay, _, summary, freeze = camera(args)
    from agent import Agent
    from evidence import Recordings

    suite = run_path(str(rounds / "visual-cues/history.py"))
    checks = rounds / "late-skip/unchanged.py"
    assert replay["digest"](checks) == suite["PRIOR_CHECKS"]
    controls = suite["controls"](args, rounds / "still-questions", replay, run_path(str(checks))["PINS"])
    assert controls == previous["controls"]
    reader = Recordings(args.benchmarks)
    persistent = Agent()
    games = {}
    for name, folder, card, role, _ in replay["sessions"](summary, freeze, "candidate", True):
        assert name == card["game"] and name not in games
        archive = folder / "pictures.tar.xz"
        assert replay["digest"](archive) == card["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, card["order"], root) == card["archive"]["pictures"]
            # After divergence these fixed requests test reset parity only.
            row = replay["compare"](args, persistent, root / role, card["players"][role], False)
        old = previous["games"][name]
        assert row["inputs"] == old["inputs"]
        first = row["first_difference_from_recorded_frame"]
        matched = old["replies"] == row["replies"]
        if name in changes:
            assert old["first_difference_from_recorded_frame"] is None
            assert first == changes[name] and not matched, (name, first)
        else:
            assert matched and first == old["first_difference_from_recorded_frame"], name
        prefix = row["requests"] if first is None else first // 4 - 1
        games[name] = dict(**row, matched_prefix=prefix, matches_control=matched)
    total = sum(g["requests"] for g in games.values())
    unchanged = sum(g["matches_control"] for g in games.values())
    assert games.keys() == previous["games"].keys() and len(games) == 32
    assert total == 9568 and unchanged == len(games) - len(changes)
    print("Matched fresh instances on", total, "requests.", file=sys.stderr, flush=True)
    return dict(reference=PARITY, matches_fresh=total, resets=len(games) - 1, unchanged=unchanged,
                controls=controls, games=games)


def intervals(args, baseline, changes):
    rounds, replay, repeat, summary, freeze = camera(args)
    prior = rounds / "visual-cues"
    pin = baseline["intervals"]["reference"]
    previous = replay["pinned"](prior / "intervals-candidate.json", pin)
    single_pin = baseline["matched_reports"]["single.json"]
    singles = replay["pinned"](prior / "single.json", single_pin)["games"]
    reference = run_path(str(prior / "intervals.py"))["reference"]
    script = rounds / "late-skip/skip_delay.py"
    assert replay["digest"](script) == repeat["SINGLE"]
    sampler = run_path(str(script))
    expected = baseline["intervals"]["limits"].copy()
    for name, tick in changes.items():
        assert expected[name]["change"] is None
        tap = ["press_key", {"key": "Space", "hold_ms": 100}]
        expected[name] = dict(last=tick, change=dict(frame=tick, original=tap, new=["skip", {}]))
    cases, limits, excluded = [], {}, {}
    matched = 0
    for name, source in sampler["recorded_games"](args, replay, summary, freeze):
        track, change = reference(replay, source)
        limits[name] = dict(last=max(track), change=change)
        assert json.loads(json.dumps(limits[name])) == expected[name], (name, change)
        # Both original windows for each affected camera begin after its first
        # changed action. No recorded image can establish the new outcome there.
        for delay in sampler["DELAYS_MS"]:
            window = sampler["first_window"](source, max(200, delay))
            old = singles[name].get(str(delay))
            if not window:
                assert old is None
                continue
            assert window == (old["request"], old["next_press"])
            if window[0] > max(track):
                assert name in changes
                continue
            assert window[1] <= max(track)
            assert sampler["compare"](replay, track, *window, delay) == old
            matched += 1
        for delays in repeat["SCHEDULES"]:
            for interval in repeat["eligible"](source, delays, sampler["delivery"]):
                if interval["request"] > max(track):
                    assert name in changes and name not in excluded
                    excluded[name] = dict(first_change=max(track), request=interval["request"],
                                          next_press=interval["next_press"], singles=len(singles[name]))
                    continue
                assert interval["next_press"] <= max(track)
                result = repeat["compare"](replay, sampler["delivery"], track, interval, delays)
                cases.append(dict(game=name, **result))
        print(name, len(cases), file=sys.stderr, flush=True)
    assert limits.keys() == expected.keys() == singles.keys() and excluded.keys() == changes.keys()
    assert matched == 88 - sum(row["singles"] for row in excluded.values())
    assert len(cases) + len(excluded) == 317
    assert json.loads(json.dumps(cases)) == [c for c in previous["cases"] if c["game"] not in excluded]
    return dict(reference=pin, single_reference=single_pin, matched_singles=matched, excluded=excluded,
                limits=limits, totals=repeat["totals"](cases),
                held=repeat["totals"]([case for case in cases if case["active_through_both"]]))


def retained(args, baseline):
    rounds = args.benchmarks / "round-entry"
    reports = {}
    pins = baseline["matched_reports"] | {"title.json": TITLE}
    for source, report in (
        ("visual-cues/question.py", "visual-cues/question-candidate.json"),
        ("visual-cues/motion.py", "visual-cues/motion-candidate.json"),
        ("visual-cues/boards.py", "visual-cues/boards-candidate.json"),
        ("late-skip/test_faults.py", "visual-cues/faults.json"),
        ("sampled-history/sampling.py", "sampled-history/sampling-candidate.json"),
        ("returning-title/test_title.py", "returning-title/title.json"),
    ):
        name = Path(report).name
        path = rounds / report
        assert sha256(path.read_bytes()).hexdigest() == pins[name], name
        expected = json.loads(path.read_bytes())
        command = [sys.executable, "-I", "-B", rounds / source, args.benchmarks, args.kit, args.build, args.pin]
        if name == "boards-candidate.json":
            command.append(str(expected["seed"]))
        assert json.loads(check_output(command)) == dict(expected, notebook=args.pin), source
        reports[name] = pins[name]
        print("Matched", name, file=sys.stderr, flush=True)
    return reports


def compare(args):
    rounds = args.benchmarks / "round-entry"
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == args.pin
    for source, pin in (
        ("still-questions/replay.py", "c0354f6e2617ace4dd72897f18773a3c799e932f844588d469fcbfa63813a71d"),
        ("late-skip/repeat.py", "a1e6517945fa2d8a00b6177bd591d056653538c5b144da0d65c330eafad8fe61"),
        ("visual-cues/history.py", "f8d19211c055da604c89be8d4c2dba7c2d5c468b15a35e7f7dbb3bc0051b3872"),
        ("visual-cues/intervals.py", "e70a6c850d9b3e89cda583efdca3e7e615ec241734f4e4989c9b9ef5e82feb3a"),
        ("visual-cues/question.py", "9941d0b5860c65b4483422953af551b4fcd7a22c20677c3aaa78e3592f419890"),
        ("visual-cues/motion.py", "285b11092d49d593ac8f493caac28727611157175d5b664ee862278cbb5c6603"),
        ("visual-cues/boards.py", "893488a32a0f46d4589d03beaf9ea93206aba54df1895bd1595ec1985a99a1f6"),
        ("late-skip/test_faults.py", "522d42fa558fc65fd3d988e5b07def5c1eee2fbfcefe5a5ec088922096d4ddad"),
        ("sampled-history/sampling.py", "6b54c4050661c6a068ed9a9ac0c2eb965f2c2e7db28d75779faf43344ba5fe5d"),
        ("returning-title/parity.py", "f4c91008a4e526d3c6d58160057bad556eff378b61b5bc66fdf54c3d261b163c"),
        ("returning-title/test_title.py", "e9201f037b390ce9f2420b185304a87af82286a9246f0c9b669348bd8cd7b16c"),
    ):
        assert sha256((rounds / source).read_bytes()).hexdigest() == pin, source
    prior = run_path(str(rounds / "returning-title/parity.py"))
    baseline = prior["pinned"](rounds / "returning-title/parity.json", PARITY)
    assert baseline["candidate"] == CONTROL
    changes = {} if args.pin == CONTROL else AIM
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        timing = pool.submit(intervals, args, baseline, changes)
        history = pool.submit(histories, args, baseline["history"], changes)
        retained_reports = pool.submit(retained, args, baseline)
        return dict(control=CONTROL, candidate=args.pin, matched_reports=retained_reports.result(),
                    history=history.result(), intervals=timing.result())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
