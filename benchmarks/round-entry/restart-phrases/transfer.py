"""Register twelve first attempts and compare five notebooks on the organizer's clock."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory


# The predecessor loads its own module named freeze. Keep this study out of that namespace.
draw = run_path(str(Path(__file__).resolve().with_name("freeze.py")))
ORDER = draw["ORDER"]
TARGETS = draw["TARGETS"]


def role_case(item, role):
    """Use the same brief for live capture, restored grading and request replay."""
    if role == "usual":
        return dict(item, registry=dict(item["registry"], controls=item["usual_controls"]))
    return item


def compare(grades):
    from registry import encoded
    from regrade import prefix

    assert grades.keys() == set(ORDER)
    # A submitted press can omit the default duration. Match camera prefixes
    # through the first physical difference and also keep the raw action hashes.
    effect = draw["comparison"]["effect"]
    effective = {role: (card, images, [effect(action) for action in actions])
                 for role, (card, images, actions) in grades.items()}
    pairs = {}
    for left, right in combinations(ORDER, 2):
        before, after = effective[left], effective[right]
        evidence = prefix(before, after)
        evidence["first_exact_difference"] = prefix(grades[left], grades[right])["first_difference"]
        if evidence["first_difference"] is not None:
            index = evidence["first_difference"] // 4 - 1
            evidence.update(before=before[2][index], after=after[2][index])
        pairs[f"{left}-{right}"] = evidence
    return dict(players={role: grades[role][0] for role in ORDER}, comparisons=pairs,
                actions_sha256={role: encoded(grades[role][2]) for role in ORDER})


def recording(root, item, pin):
    from panel import digest, read

    result = read(root / "result.json")
    assert result["registration"] == pin and result["game"] == item["game"]
    assert result["order"] == item["order"] and result["archive"]["roles"] == len(ORDER)
    archive = root / "pictures.tar.xz"
    assert archive.stat().st_size == result["archive"]["bytes"]
    assert digest(archive) == result["archive"]["sha256"]
    return result


def capture(args, study, item, players):
    from match import play
    from registry import save

    root = args.output / "games" / item["game"]
    if root.exists():
        recording(root, item, args.pin)
        print("Existing capture", item["game"])
        return
    folders, grades, failures = {}, {}, []
    for role in item["order"]:
        case = role_case(item, role)
        folders[role], grades[role] = play(args, study.judge, case, role, players[role], failures)
    result = dict(registration=args.pin, game=item["game"], order=item["order"],
                  invalid=failures, **compare(grades))
    root.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root.parent) as tmp:
        stage = Path(tmp) / "capture"
        result["archive"] = study.archive.pack(folders, stage / "pictures.tar.xz")
        save(stage / "result.json", result)
        stage.rename(root)
    print(item["game"], "complete", result["archive"], flush=True)


def recheck(args, study, item, players, server, restored):
    from panel import digest, read

    name = item["game"]
    root = args.output / "games" / name
    result = recording(root, item, args.pin)
    grades, replies = {}, {}
    with TemporaryDirectory() as tmp:
        dest = Path(tmp).resolve()
        count = study.archive.restore(root / "pictures.tar.xz", item["order"], dest)
        assert count == result["archive"]["pictures"]
        for role in item["order"]:
            card = result["players"][role]
            grades[role], answer = restored(
                args, study.judge, server, name, role, role_case(item, role), players[role], dest / role, card
            )
            assert answer["matched"] == card["steps"] == 299
            assert card["pictures"] == 1196 and card["receipts"] == 298
            study.deadline(answer["latency"])
            replies[role] = answer
        assert result == dict(result, **compare(grades))

    path = root / "replay.json"
    if path.exists():
        # Fresh callback times vary. Enforce the deadline on both runs and compare every other field.
        previous = read(path)["replays"]
        for role, answer in replies.items():
            latency = previous[role]["latency"]
            study.deadline(latency)
            answer["latency"] = latency
    replay = dict(result=digest(root / "result.json"), game=name, replays=replies)
    study.transfer["retain"](path, replay, args.record)
    report = dict(result=replay["result"], replay=digest(path), invalid=len(result["invalid"]),
                  paired=result["comparisons"]["r32-r33"], wording=result["comparisons"]["r33-usual"],
                  live_ms=max(card["relay_ms"]["maximum"] for card in result["players"].values()),
                  replay_ms=max(reply["latency"]["maximum_ms"] for reply in replies.values()))
    return result, report


def checkpoint(results, seconds):
    scores = {}
    for name, result in results.items():
        scores[name] = {role: card["scores"][seconds]["points"] for role, card in result["players"].items()}
    comparisons = {}
    for role in ("r32", "r389", "periodic", "usual"):
        outcomes = dict(wins=[], ties=[], losses=[])
        for name, row in scores.items():
            margin = row["r33"] - row[role]
            outcome = "wins" if margin > 0 else "losses" if margin < 0 else "ties"
            outcomes[outcome].append(name)
        comparisons[role] = outcomes
    return dict(points=scores, vs=comparisons)


def verdict(cutoffs):
    point = cutoffs[str(TARGETS["seconds"])]
    vs = point["vs"]
    observed = dict(scored=sum(row["r33"] > 0 for row in point["points"].values()),
                    wins_over_r32=len(vs["r32"]["wins"]), losses_to_r32=len(vs["r32"]["losses"]),
                    wins_over_periodic=len(vs["periodic"]["wins"]))
    checks = dict(scored=observed["scored"] >= TARGETS["scored"],
                  wins_over_r32=observed["wins_over_r32"] >= TARGETS["wins_over_r32"],
                  losses_to_r32=observed["losses_to_r32"] <= TARGETS["losses_to_r32"],
                  wins_over_periodic=observed["wins_over_periodic"] >= TARGETS["wins_over_periodic"])
    return dict(targets=TARGETS, observed=observed, checks=checks, transfer_target_met=all(checks.values()))


def verify(args, study, plan, players):
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    restored = run_path(str(args.benchmarks / "round-entry/one-key/verify.py"))["restored"]
    sys.path.insert(0, str(args.source))
    results, games = {}, {}
    for name in plan["names"]:
        results[name], games[name] = recheck(args, study, plan["games"][name], players, server, restored)
    cutoffs = {seconds: checkpoint(results, seconds) for seconds in ("30", "60")}
    cards = [card for result in results.values() for card in result["players"].values()]
    totals = {key: sum(card[key] for card in cards) for key in ("steps", "pictures", "receipts")}
    totals.update(episodes=len(cards), invalid=sum(game["invalid"] for game in games.values()),
                  maximum_live_ms=max(game["live_ms"] for game in games.values()),
                  maximum_replay_ms=max(game["replay_ms"] for game in games.values()))
    report = dict(registration=args.pin, freeze=plan["freeze"], games=games, totals=totals,
                  checkpoints=cutoffs, **verdict(cutoffs))
    study.transfer["retain"](args.output / "summary.json", report, args.record)
    print(totals, report["observed"], "Transfer target met", report["transfer_target_met"])


def run(args):
    frozen, pool, study, books = draw["freeze"](args)
    from panel import digest, read

    retain = study.transfer["retain"]
    lock = args.output / "freeze.json"
    retain(lock, frozen, args.task == "freeze")
    if args.task == "freeze":
        print(lock.name, digest(lock))
        return
    registration = args.output / "registration.json"
    if args.task == "register":
        if args.pin != digest(lock):
            raise ValueError("Incorrect freeze digest")
        plan = draw["register"](pool, args.pin, args.comment, read(args.phrases))
        retain(registration, plan)
        print(registration.name, digest(registration), plan["names"])
        return
    if args.pin != digest(registration):
        raise ValueError("Incorrect registration digest")
    published = read(registration)
    plan = draw["register"](pool, digest(lock), published["comment"], published["phrases"])
    if plan != published:
        raise ValueError("The registered draw or wording changed")
    with TemporaryDirectory() as tmp:
        args.books = Path(tmp).resolve()
        for role, book in books.items():
            copyfile(book, args.books / f"{role}.ipynb")
        if args.task == "play":
            if args.name not in plan["games"]:
                raise ValueError("Supply a registered game")
            capture(args, study, plan["games"][args.name], frozen["players"])
        else:
            verify(args, study, plan, frozen["players"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="task", required=True)
    for task in ("freeze", "register", "play", "verify"):
        command = modes.add_parser(task)
        for field in ("benchmarks", "kit", "source", "cache", "r30", "r31", "r32", "r33", "books", "output"):
            command.add_argument(field, type=lambda value: Path(value).resolve())
        if task != "freeze":
            command.add_argument("pin", help="Freeze SHA-256 for register, registration SHA-256 for play or verify")
        if task == "register":
            command.add_argument("comment", type=int, help="Public freeze comment number")
            command.add_argument("phrases", type=Path, help="JSON array of three authors' four sentences each")
        if task == "play":
            command.add_argument("name")
            command.add_argument("--scratch", type=lambda value: Path(value).resolve(), required=True)
            command.add_argument("--retry-invalid", action="store_true")
        if task == "verify":
            command.add_argument("--record", action="store_true", help="Write the initial replay and summary receipts")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    run(parser.parse_args())
