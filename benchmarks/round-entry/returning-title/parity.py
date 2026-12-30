"""Check returned-title decisions separately from replay parity on the other games."""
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


CONTROL = "f2c8e31715dc7612a030220322a0fd9f4487e68828e0c8a86022cfb0fd523fcb"
PARITY = "498f828e68189f560cbdc302f73ff71d620b8bdca9d4050007e4229df0150eb8"
SAMPLING = "085a7d3ff430abd39ec82b3e76b12488d89b1ba34e5508231332e5dc71ec7230"
RETURNS = {"bwalls": 388, "liftup": 624}
TAP = ["press_key", {"key": "Space", "hold_ms": 100}]


def pinned(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def load_camera(args):
    rounds = args.benchmarks / "round-entry"
    study = rounds / "still-questions"
    replay = run_path(str(study / "replay.py"))
    repeat = run_path(str(rounds / "late-skip/repeat.py"))
    summary = pinned(study / "episodes/summary.json", repeat["SUMMARY"])
    plan = pinned(study / "registration.json", summary["registration"])
    freeze = pinned(study / "freeze.json", plan["freeze"])
    pinned(study / "replay-candidate.json", repeat["REPLAY"])
    replay["library"]["opening"]["installed"](args)
    return rounds, replay, repeat, summary, freeze


def histories(args, pin):
    rounds, replay, _, summary, freeze = load_camera(args)
    from agent import Agent
    from evidence import Recordings

    earlier = rounds / "visual-cues"
    previous = pinned(earlier / "history.json", pin)
    suite = run_path(str(earlier / "history.py"))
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
            # After a change, the remaining fixed requests only test reset parity.
            row = replay["compare"](args, persistent, root / role, card["players"][role], False)
        old = previous["games"][name]
        assert row["inputs"] == old["inputs"]
        first = row["first_difference_from_recorded_frame"]
        matched = old["replies"] == row["replies"]
        if name in RETURNS:
            assert old["first_difference_from_recorded_frame"] is None
            assert first == RETURNS[name] and not matched, name
        else:
            assert matched and first == old["first_difference_from_recorded_frame"], name
        prefix = row["requests"] if first is None else first // 4 - 1
        games[name] = dict(**row, matched_prefix=prefix, matches_control=matched)
    total = sum(g["requests"] for g in games.values())
    unchanged = sum(g["matches_control"] for g in games.values())
    assert len(games) == 32 and total == 9568 and unchanged == 30
    print("Matched fresh instances on", total, "requests.", file=sys.stderr, flush=True)
    return dict(reference=pin, matches_fresh=total, resets=len(games) - 1, unchanged=unchanged,
                controls=controls, games=games)


def intervals(args, pin):
    rounds, replay, repeat, summary, freeze = load_camera(args)
    previous = pinned(rounds / "visual-cues/intervals-candidate.json", pin)
    reference = run_path(str(rounds / "visual-cues/intervals.py"))["reference"]
    single = rounds / "late-skip/skip_delay.py"
    assert replay["digest"](single) == repeat["SINGLE"]
    sampler = run_path(str(single))
    expected = previous["limits"].copy()
    for name, tick in RETURNS.items():
        assert expected[name]["change"] is None
        expected[name] = dict(last=tick, change=dict(frame=tick, original=["skip", {}], new=TAP))
    cases, limits = [], {}
    for name, source in sampler["recorded_games"](args, replay, summary, freeze):
        # Stop each comparison at the first action that would alter later pictures.
        track, change = reference(replay, source)
        limits[name] = dict(last=max(track), change=change)
        assert json.loads(json.dumps(limits[name])) == expected[name], (name, change)
        for delays in repeat["SCHEDULES"]:
            for interval in repeat["eligible"](source, delays, sampler["delivery"]):
                assert interval["next_press"] <= max(track)
                result = repeat["compare"](replay, sampler["delivery"], track, interval, delays)
                cases.append(dict(game=name, **result))
        print(name, len(cases), file=sys.stderr, flush=True)
    assert limits.keys() == expected.keys()
    assert len(cases) == 317 and json.loads(json.dumps(cases)) == previous["cases"]
    return dict(reference=pin, limits=limits, totals=repeat["totals"](cases),
                held=repeat["totals"]([case for case in cases if case["active_through_both"]]))


def retained(args, baseline):
    rounds = args.benchmarks / "round-entry"
    suite = run_path(str(rounds / "sampled-history/parity.py"))
    reports = {}
    for source, name in suite["COMPARISONS"]:
        if name in ("history.json", "intervals-candidate.json"):
            continue
        pin = baseline["matched_reports"][name]
        expected = pinned(rounds / "visual-cues" / name, pin)
        assert expected["notebook"] == baseline["control"]
        command = [sys.executable, "-I", "-B", rounds / source, args.benchmarks, args.kit, args.build, args.pin]
        if name == "boards-candidate.json":
            command.append(str(expected["seed"]))
        assert json.loads(check_output(command)) == dict(expected, notebook=args.pin), source
        reports[name] = pin
        print("Matched", name, file=sys.stderr, flush=True)
    assert len(reports) == 5
    sampling = rounds / "sampled-history/sampling.py"
    expected = pinned(sampling.with_name("sampling-candidate.json"), SAMPLING)
    assert expected["notebook"] == CONTROL
    result = check_output([sys.executable, "-I", "-B", sampling, args.benchmarks, args.kit, args.build, args.pin])
    assert json.loads(result) == dict(expected, notebook=args.pin)
    reports["sampling-candidate.json"] = SAMPLING
    print("Matched sampling-candidate.json", file=sys.stderr, flush=True)
    return reports


def compare(args):
    rounds = args.benchmarks / "round-entry"
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == args.pin
    baseline = pinned(rounds / "sampled-history/parity.json", PARITY)
    assert baseline["candidate"] == CONTROL
    for source, pin in (
        ("still-questions/replay.py", "c0354f6e2617ace4dd72897f18773a3c799e932f844588d469fcbfa63813a71d"),
        ("late-skip/repeat.py", "a1e6517945fa2d8a00b6177bd591d056653538c5b144da0d65c330eafad8fe61"),
        ("visual-cues/history.py", "f8d19211c055da604c89be8d4c2dba7c2d5c468b15a35e7f7dbb3bc0051b3872"),
        ("visual-cues/intervals.py", "e70a6c850d9b3e89cda583efdca3e7e615ec241734f4e4989c9b9ef5e82feb3a"),
        ("sampled-history/parity.py", "4c4d797b2e9addf218d723d8689756765cd1cf76fe3ae06b2b729e9406ec3712"),
        ("sampled-history/sampling.py", "6b54c4050661c6a068ed9a9ac0c2eb965f2c2e7db28d75779faf43344ba5fe5d"),
    ):
        assert sha256((rounds / source).read_bytes()).hexdigest() == pin, source
    # Isolate player imports and per-process caches across the three independent checks.
    pins = baseline["matched_reports"]
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        timing = pool.submit(intervals, args, pins["intervals-candidate.json"])
        history = pool.submit(histories, args, pins["history.json"])
        prior = pool.submit(retained, args, baseline)
        return dict(control=CONTROL, candidate=args.pin, matched_reports=prior.result(),
                    history=history.result(), intervals=timing.result())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
