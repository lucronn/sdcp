"""Freeze, register, play and independently replay the unused paired-control games."""
from argparse import ArgumentParser
from itertools import combinations
import os
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
from freeze import ORDER, TARGETS, freeze, register


def retain(path, report, write=True):
    """Create a complete receipt once. Subsequent passes must reproduce it."""
    from panel import read
    from registry import save

    if write and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as tmp:
            staged = Path(tmp) / path.name
            save(staged, report)
            os.link(staged, path)
    if read(path) != report:
        raise ValueError(f"Changed comparison or inputs in {path}")


def compare(grades):
    from registry import encoded
    from regrade import prefix

    assert grades.keys() == set(ORDER)
    pairs = {}
    for left, right in combinations(ORDER, 2):
        older, newer = grades[left], grades[right]
        evidence = prefix(older, newer)
        if evidence["first_difference"] is not None:
            index = evidence["first_difference"] // 4 - 1
            evidence.update(before=older[2][index], after=newer[2][index])
        pairs[f"{left}-{right}"] = evidence
    return dict(players={key: grades[key][0] for key in ORDER}, comparisons=pairs,
                actions_sha256={key: encoded(grades[key][2]) for key in ORDER})


def capture(args, judge, case, players):
    from evidence import Recordings
    from match import play
    from registry import save

    output = args.output / "games" / case["game"]
    if output.exists():
        recording(output, case, args.pin)
        print("Existing capture", case["game"])
        return
    folders, grades, failures = {}, {}, []
    for role in case["order"]:
        folders[role], grades[role] = play(args, judge, case, role, players[role], failures)
    result = dict(registration=args.pin, game=case["game"], order=case["order"],
                  invalid=failures, **compare(grades))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "capture"
        stage.mkdir()
        result["archive"] = Recordings(args.benchmarks).pack(folders, stage / "pictures.tar.xz")
        save(stage / "result.json", result)
        stage.rename(output)


def recording(root, case, pin):
    from panel import digest, read

    result = read(root / "result.json")
    assert result["registration"] == pin and result["game"] == case["game"]
    assert result["order"] == case["order"] and result["archive"]["roles"] == len(ORDER)
    archive = root / "pictures.tar.xz"
    assert archive.stat().st_size == result["archive"]["bytes"]
    assert digest(archive) == result["archive"]["sha256"]
    return result


def decisions(modules, judge, folder, card):
    """Trace a separate, untimed copy after the packaged server has finished."""
    from panel import digest

    import agent
    from gga.protocol import Observation, ToolSpec

    assert Path(agent.__file__).resolve() == modules / "agent.py"
    assert digest(Path(agent.__file__)) == card["agent"]
    choose = agent.OneKeyTiming.choose
    fired = []

    def observe(state):
        plan = choose(state)
        if plan == (8, 2):
            if state.paired == "release" and state.attempts == state.count == 1 and state.repeat_opening:
                fired.append(dict(rule="repeat", frame=state.frame, launch=state.launch))
            if state.paired == "jump" and state.attempts == 0 and state.rise and state.lift:
                fired.append(dict(rule="jump", frame=state.frame, launch=state.launch))
        return plan

    player = agent.Agent()
    with patch.object(agent.OneKeyTiming, "choose", observe):
        for row, _, packet, catalog, _ in judge.camera(folder, card["steps"], judge.serialize):
            reply = player.step(Observation(**packet), [ToolSpec(**item) for item in catalog])
            assert not reply.meta.get("error") and (reply.tool, reply.params) == (row["tool"], row["params"])
    return fired


def recheck(args, judge, case, players, server, restored, deadline):
    from evidence import Recordings
    from panel import digest, read

    name = case["game"]
    root = args.output / "games" / name
    result = recording(root, case, args.pin)
    grades, replies = {}, {}
    with TemporaryDirectory() as tmp:
        dest = Path(tmp).resolve()
        count = Recordings(args.benchmarks).restore(root / "pictures.tar.xz", case["order"], dest)
        assert count == result["archive"]["pictures"]
        for role in case["order"]:
            card = result["players"][role]
            grades[role], answer = restored(
                args, judge, server, name, role, case, players[role], dest / role, card
            )
            assert answer["matched"] == card["steps"] == 299
            assert card["pictures"] == 1196 and card["receipts"] == 298
            deadline(answer["latency"])
            replies[role] = answer
        assert result == dict(result, **compare(grades))
        fired = decisions(args.r31 / "modules", judge, dest / "r31", grades["r31"][0])
    path = root / "replay.json"
    if path.exists():
        previous = read(path)["replays"]
        for role, answer in replies.items():
            latency = previous[role]["latency"]
            deadline(latency)
            answer["latency"] = latency
    replay = dict(result=digest(root / "result.json"), game=name, replays=replies, fired=fired)
    retain(path, replay, args.record)
    item = dict(result=replay["result"], replay=digest(path), fired=fired, invalid=len(result["invalid"]),
                paired=result["comparisons"]["r30-r31"],
                live_ms=max(card["relay_ms"]["maximum"] for card in result["players"].values()),
                replay_ms=max(reply["latency"]["maximum_ms"] for reply in replies.values()))
    return result, item


def checkpoint(results, seconds):
    scores = {}
    for name, result in results.items():
        scores[name] = {role: card["scores"][seconds]["points"] for role, card in result["players"].items()}
    comparisons = {}
    for role in ("r30", "r389", "periodic"):
        outcomes = dict(wins=[], ties=[], losses=[])
        for name, row in scores.items():
            margin = row["r31"] - row[role]
            outcome = "wins" if margin > 0 else "losses" if margin < 0 else "ties"
            outcomes[outcome].append(name)
        comparisons[role] = outcomes
    return dict(points=scores, vs=comparisons)


def verify(args, judge, plan, players):
    study = args.benchmarks / "round-entry"
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    restored = run_path(str(study / "one-key/verify.py"))["restored"]
    deadline = run_path(str(study / "combined/replay.py"))["deadline"]
    sys.path[:0] = [str(args.r31 / "modules"), str(args.source)]
    results, games = {}, {}
    for name in plan["names"]:
        results[name], games[name] = recheck(args, judge, plan["games"][name], players, server, restored, deadline)
    cutoffs = {seconds: checkpoint(results, seconds) for seconds in ("30", "60")}
    comparison = cutoffs[str(TARGETS["seconds"])]["vs"][TARGETS["opponent"]]
    met = (len(comparison["wins"]) >= TARGETS["minimum_wins"]
           and len(comparison["losses"]) <= TARGETS["maximum_losses"])
    cards = [card for result in results.values() for card in result["players"].values()]
    totals = {key: sum(card[key] for card in cards) for key in ("steps", "pictures", "receipts")}
    totals.update(episodes=len(cards), invalid=sum(game["invalid"] for game in games.values()),
                  maximum_live_ms=max(game["live_ms"] for game in games.values()),
                  maximum_replay_ms=max(game["replay_ms"] for game in games.values()))
    report = dict(registration=args.pin, freeze=plan["freeze"], games=games, totals=totals,
                  checkpoints=cutoffs, targets=TARGETS, transfer_target_met=met)
    retain(args.output / "summary.json", report, args.record)
    print(totals, comparison, "Transfer target met", met)


def run(args):
    frozen, selected, judge, books = freeze(args)
    from panel import digest

    lock = args.output / "freeze.json"
    retain(lock, frozen, args.task == "freeze")
    if args.task == "freeze":
        print(lock.name, digest(lock))
        return
    if args.task == "register" and args.pin != digest(lock):
        raise ValueError("Incorrect freeze digest")
    registration = args.output / "registration.json"
    plan = register(selected, digest(lock))
    retain(registration, plan, args.task == "register")
    if args.task == "register":
        print(registration.name, digest(registration), plan["names"])
        return
    if args.pin != digest(registration):
        raise ValueError("Incorrect registration digest")
    with TemporaryDirectory() as tmp:
        args.books = Path(tmp).resolve()
        for role, book in books.items():
            copyfile(book, args.books / f"{role}.ipynb")
        if args.task == "play":
            if args.name not in plan["games"]:
                raise ValueError("Supply a registered game")
            capture(args, judge, plan["games"][args.name], frozen["players"])
        else:
            verify(args, judge, plan, frozen["players"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="task", required=True)
    for task in ("freeze", "register", "play", "verify"):
        command = modes.add_parser(task)
        for field in ("benchmarks", "kit", "source", "cache", "r30", "r31", "books", "output"):
            command.add_argument(field, type=lambda value: Path(value).resolve())
        if task != "freeze":
            command.add_argument("pin", help="Freeze SHA-256 for register, registration SHA-256 for play or verify")
        if task == "play":
            command.add_argument("name")
            command.add_argument("--scratch", type=lambda value: Path(value).resolve(), required=True)
            command.add_argument("--retry-invalid", action="store_true")
        if task == "verify":
            command.add_argument("--record", action="store_true", help="Write the initial replay and summary receipts")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    run(parser.parse_args())
