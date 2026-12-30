"""Compare installed replies with revision 48 and replay supported delay windows."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


PARENT = "5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3"
REFERENCE = "5b62f840a68804706d6bef047cc6c6b241851c2fdf2507a45efee0dfd6f51c40"
EQUIVALENCE = "0b4eacd4195626f6a056ca271e47252115c2c14a909287e27c0ac28ec92c4146"
PARITY = "021980b665f8a9e56bd63b38143c739b4d6fb36c89de0c0aff7438512dc2dd64"
LANDING = "617ee009e80b38b13721f353d2e31d8c2e36347813cb4c13bc7ac489892fa27c"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
HELPERS = {
    "still-questions/replay.py": "c0354f6e2617ace4dd72897f18773a3c799e932f844588d469fcbfa63813a71d",
    "late-skip/repeat.py": "a1e6517945fa2d8a00b6177bd591d056653538c5b144da0d65c330eafad8fe61",
    "visual-cues/history.py": "f8d19211c055da604c89be8d4c2dba7c2d5c468b15a35e7f7dbb3bc0051b3872",
    "visual-cues/intervals.py": "e70a6c850d9b3e89cda583efdca3e7e615ec241734f4e4989c9b9ef5e82feb3a",
    "visual-cues/question.py": "9941d0b5860c65b4483422953af551b4fcd7a22c20677c3aaa78e3592f419890",
    "visual-cues/motion.py": "285b11092d49d593ac8f493caac28727611157175d5b664ee862278cbb5c6603",
    "visual-cues/boards.py": "893488a32a0f46d4589d03beaf9ea93206aba54df1895bd1595ec1985a99a1f6",
    "late-skip/test_faults.py": "522d42fa558fc65fd3d988e5b07def5c1eee2fbfcefe5a5ec088922096d4ddad",
    "sampled-history/sampling.py": "6b54c4050661c6a068ed9a9ac0c2eb965f2c2e7db28d75779faf43344ba5fe5d",
    "returning-title/parity.py": "f4c91008a4e526d3c6d58160057bad556eff378b61b5bc66fdf54c3d261b163c",
    "returning-title/test_title.py": "e9201f037b390ce9f2420b185304a87af82286a9246f0c9b669348bd8cd7b16c",
}


def read(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin, path
    return json.loads(raw)


def script(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin, path
    return run_path(str(path))


def histories(args, baseline, changes):
    suite = script(args.rounds / "release-aim/parity.py", PARITY)
    report = suite["histories"](args, baseline["history"], changes)
    # The helper's original reference is the earlier release-aim comparison.
    report["reference"] = REFERENCE
    return report


def intervals(args, prior, changes, names):
    """Replay only windows supported by the unmodified action prefix."""
    suite = script(args.rounds / "release-aim/parity.py", PARITY)
    rounds, replay, repeat, summary, freeze = suite["camera"](args)
    sampler = script(rounds / "late-skip/skip_delay.py", repeat["SINGLE"])
    reference = run_path(str(rounds / "visual-cues/intervals.py"))["reference"]
    singles = read(rounds / "visual-cues/single.json", prior["single_reference"])["games"]
    expected = prior["limits"].copy()
    assert singles.keys() == expected.keys()
    for name, frame in changes.items():
        tap = ["press_key", {"key": "Space", "hold_ms": 100}]
        expected[name] = dict(last=frame, change=dict(frame=frame, original=tap, new=["skip", {}]))
    limits, excluded, cases, changed = {}, {}, [], []
    single_count = 0

    def selected(*args):
        return (row for row in replay["sessions"](*args) if row[0] in names)

    for name, source in sampler["recorded_games"](args, dict(replay, sessions=selected), summary, freeze):
        track, change = reference(replay, source)
        last = max(track)
        limits[name] = dict(last=last, change=change)
        assert json.loads(json.dumps(limits[name])) == expected[name], (name, change)
        for delay in sampler["DELAYS_MS"]:
            window = sampler["first_window"](source, max(200, delay))
            old = singles[name].get(str(delay))
            if window is None:
                assert old is None
                continue
            assert window == (old["request"], old["next_press"])
            if window[1] > last:
                assert name in prior["excluded"]
                continue
            assert sampler["compare"](replay, track, *window, delay) == old
            single_count += 1
        for delays in repeat["SCHEDULES"]:
            for window in repeat["eligible"](source, delays, sampler["delivery"]):
                if window["next_press"] > last:
                    assert name in prior["excluded"] or name in changes
                    excluded[name] = excluded.get(name, 0) + 1
                    continue
                result = repeat["compare"](replay, sampler["delivery"], track, window, delays)
                if name in changes:
                    # Earlier reactions must match. At the new decision the
                    # delayed player may lack evidence for the correction.
                    difference = result["first_difference"]
                    assert difference is None or difference == dict(
                        frame=last, expected=change["new"], actual=change["original"]), difference
                    changed.append(dict(game=name, **result))
                else:
                    cases.append(dict(game=name, **result))
        print(name, len(cases), len(changed), file=sys.stderr, flush=True)
    assert limits.keys() == set(names)
    return limits, cases, single_count, changed, excluded


def timing_summary(rounds, prior, changes, jobs):
    previous = read(rounds / "visual-cues/intervals-candidate.json", prior["reference"])
    repeat = run_path(str(rounds / "late-skip/repeat.py"))
    limits, excluded, cases, changed = {}, {}, [], []
    single_count = 0
    for job in jobs:
        checks, matched, count, new_pairs, skipped = job.result()
        assert not checks.keys() & limits.keys()
        limits.update(checks)
        excluded.update(skipped)
        cases.extend(matched)
        changed.extend(new_pairs)
        single_count += count
    assert limits.keys() == prior["limits"].keys()
    assert single_count == prior["matched_singles"]
    retained = [case for case in previous["cases"]
                if case["game"] not in changes and case["game"] not in prior["excluded"]]
    assert json.loads(json.dumps(sorted(cases, key=lambda row: row["game"]))) == retained
    assert len(cases) + len(changed) + sum(excluded.values()) == len(previous["cases"])
    if changes:
        # Only the last pair spans the frame that establishes the turn.
        assert [case["request"] for case in changed] == [8, 28, 48]
        assert [case["first_difference"] is None for case in changed] == [True, True, False]
    return dict(reference=prior["reference"], single_reference=prior["single_reference"],
                matched_singles=single_count, unchanged_pairs=repeat["totals"](cases),
                changed_game_pairs=changed, excluded_pairs=excluded, limits=limits)


def landing(args):
    """Require exact action parameters under both phrasings, without restarting the agents."""
    rounds = args.rounds
    prior = script(rounds / "landing/regression.py", LANDING)
    entry = script(rounds / "single-opening/opening.py", OPENING)
    turns = script(args.benchmarks / "unfamiliar-paddle/camera_replay.py", CAMERA)["camera_turns"]
    entry["installed"](args)
    from agent import Agent
    from evidence import Recordings
    from gga.protocol import ToolSpec
    from kaggle_evaluation.core.relay import Client

    expected = read(rounds / "landing/equivalence.json", EQUIVALENCE)
    assert expected["passed"] and expected["notebook"] == expected["camera_notebook"] == PARENT
    episodes = rounds / "landing/episodes"
    panel = read(episodes / "summary.json", expected["summary"])
    assert panel["players"]["candidate"] == PARENT and panel["panel_passed"]
    plan = read(rounds / "named-controls/registration.json", expected["registration"])
    case = plan["games"][prior["GAME"]]
    written, labelled = case["registry"]["controls"], case["labelled_controls"]
    assert written != labelled
    player, alternate = Agent(), Agent()
    reader = Recordings(args.benchmarks)
    serialize = partial(Client.serialize_request, None)
    trials = []
    for delay, pair in zip(prior["DELAYS"], panel["pairs"], strict=True):
        row = pair["live"]["candidate"]
        previous = expected["trials"][str(delay)]
        folder = episodes / str(delay)
        assert pair["delay_ms"] == delay and previous["report"] == row["report"]
        report = read(folder / "candidate.json", row["report"])
        archive = folder / "candidate.tar.xz"
        assert entry["digest"](archive) == row["archive"]["sha256"] == report["archive"]["sha256"]
        card = report["recorded"]
        assert card["notebook"] == report["replay"]["notebook"] == PARENT
        assert card["seed"] == case["seed"] and report["delay_ms"] == delay
        wires = sha256()
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, ["candidate"], root) == row["archive"]["pictures"]
            entry["panel"]["verify_files"](root / "candidate", card["evidence"])
            stream = turns(root / "candidate", card["steps"], serialize)
            for count, (turn, wire, packet, catalog, _) in enumerate(stream, 1):
                frame = packet["frame"]
                if count == 1:
                    assert frame == 4 and not packet["last_action"]
                    assert not trials or player.elapsed > packet["elapsed_s"]
                assert packet["info"]["controls"] == written
                assert not {"title", "game", "game_id", "genre"}.intersection(packet["info"])
                wires.update(bytes.fromhex(wire["wire_sha256"]))
                request = packet, [ToolSpec(**tool) for tool in catalog]
                recorded = [turn["tool"], turn["params"]]
                assert entry["step"](player, request, written) == recorded, (delay, frame)
                assert entry["step"](alternate, request, labelled) == recorded, (delay, frame)
        assert wires.hexdigest() == previous["ordered_requests"] == card["ordered_requests"]
        assert count == card["steps"] == previous["matched"] == report["replay"]["matching"]
        trials.append(dict(delay_ms=delay, matched=count, ordered_requests=wires.hexdigest()))
        print("JUJUMP", delay, count, file=sys.stderr, flush=True)
    total = sum(t["matched"] for t in trials)
    assert total == 4185
    return dict(reference=EQUIVALENCE, matched=total, resets=len(trials) - 1, trials=trials)


def compare(args):
    args.rounds = args.benchmarks / "round-entry"
    baseline = read(args.rounds / "landing/parity.json", REFERENCE)
    assert baseline["candidate"] == PARENT
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == args.pin
    for source, pin in HELPERS.items():
        assert sha256((args.rounds / source).read_bytes()).hexdigest() == pin, source
    changes = {} if args.pin == PARENT else {"tilted": 64}
    suite = script(args.rounds / "release-aim/parity.py", PARITY)
    # A delayed trial starts with its own player, so game groups can run
    # independently. The reset checks each keep one agent across all games.
    prior = baseline["intervals"]
    games = list(prior["limits"])
    with ProcessPoolExecutor(max_workers=5, mp_context=get_context("spawn")) as pool:
        timing = [pool.submit(intervals, args, prior, changes, games[i::3]) for i in range(3)]
        history = pool.submit(histories, args, baseline, changes)
        jumps = pool.submit(landing, args)
        retained = suite["retained"](args, baseline)
        assert retained == baseline["matched_reports"]
        return dict(control=PARENT, candidate=args.pin, matched_reports=retained,
                    history=history.result(), intervals=timing_summary(args.rounds, prior, changes, timing),
                    landing=jumps.result())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        parser.add_argument(key, type=lambda value: Path(value).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(parser.parse_args()), indent=2, allow_nan=False))
