"""Verify the installed candidate on the twelve minutes in the revision 30 movement panel."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


PANEL = "438acb3c15fec515a6ffca6f01763d3ba3531049a02088bfa9527b5c5fd6a18a"
TARGETS = {"monjum": 29, "floater": 145}


def movement(args):
    combined = args.benchmarks / "round-entry/combined"
    args.variant = "movement"
    args.recordings = combined / "recordings"
    return run_path(str(combined / "replay.py"))


def inputs(args, combined):
    judge, plan, previous = combined["panel"](args)
    from panel import digest, read

    rounds = args.benchmarks / "round-entry"
    for path, pin in combined["HISTORY"].items():
        assert digest(rounds / path) == pin, path
    panel = rounds / "combined/panel.json"
    assert digest(panel) == PANEL
    prior = read(panel)
    assert prior["variant"] == args.variant and prior["registrations"] == plan["registrations"]
    assert list(prior["games"]) == plan["names"]
    assert prior["build"] == digest(args.build / "build.json")
    assert prior["notebook"] == prior["release"] == previous["notebook"]

    book = args.candidate / "sdcp-contest.ipynb"
    player = judge.identity(book)
    build = read(args.candidate / "build.json")
    assert build["previous"] == previous["notebook"]
    assert build["patches"] == read(args.build / "build.json")["patches"] | {
        "paired.patch": digest(Path(__file__).with_name("paired.patch"))
    }
    assert player == dict(notebook=build["notebook"], modules=build["files"])
    files = player["modules"]
    assert len(files) == 34 and files.keys() == previous["modules"].keys()
    assert [name for name in files if files[name] != previous["modules"][name]] == ["agent.py"]
    assert not read(args.candidate / "imports.json")["errors"]
    assert all(digest(args.candidate / "modules" / name) == pin for name, pin in files.items())
    return judge, plan, prior, book, player


def play(args):
    combined = movement(args)
    judge, plan, _, _, player = inputs(args, combined)
    from board_trial import record

    args.names = list(TARGETS)
    args.build = args.candidate
    record(args, judge, plan, player, "r31")


def game(args, combined, judge, archive, restored, case, prior, player, client, dest):
    from experiment import first_change
    from panel import digest, read
    from registry import encoded
    from regrade import prefix
    from verify import replay

    name = case["game"]
    pin, _, before, source = combined["trajectory"](args, judge, archive, case, dest, restored)
    original, _, commands = before
    assert pin == prior["parent_result"] and source == prior["source"]
    assert original["scores"] == prior["scores"] and encoded(commands) == prior["actions_sha256"]
    assert original["ordered_requests"] == prior["replay"]["requests"]
    assert original["steps"] == prior["replay"]["matched"] == 299
    assert original["receipts"] == prior["receipts"] == 298 and original["pictures"] == prior["pictures"] == 1196
    combined["deadline"](prior["replay"]["latency"])

    # Only an identical replay can borrow a previous minute's delivered inputs and scores.
    selected = before
    folder = args.results / name
    fresh = folder.is_dir()
    if fresh:
        selected = restored(judge, archive, case, folder, "r31", dest, player)
        manifest = folder / "capture.json"
        capture = read(manifest)
        source = dict(path=f"paired-controls/recordings/{name}/capture.json", role="r31",
                      sha256=digest(manifest), archive=capture["archive"]["sha256"],
                      notebook=player["notebook"], invalid=len(capture["invalid"]))

    card, _, actions = selected
    paired = prefix(before, selected)
    split = first_change(before, selected)
    assert split is None or split > paired["matched_pictures"]
    assert fresh == (paired["first_difference"] is not None), name
    if fresh:
        index = paired["first_difference"] // 4 - 1
        paired.update(before=commands[index], after=actions[index])
    answer = replay(client, judge, dest / source["role"], card)
    assert answer["matched"] == card["steps"] == 299 and card["pictures"] == 1196 and card["receipts"] == 298
    combined["deadline"](answer["latency"])
    print(name, source["role"], paired["first_difference"], split, card["scores"]["30"]["points"],
          card["scores"]["60"]["points"], answer["latency"], file=sys.stderr, flush=True)
    return dict(source=source, fresh=fresh, parent_source=prior["source"], parent=original["scores"],
                original_requests=original["ordered_requests"], paired=paired, first_picture=split,
                scores=card["scores"], pictures=card["pictures"], receipts=card["receipts"],
                calls=card["calls"], actions_sha256=encoded(actions), live_ms=card["relay_ms"], replay=answer)


def compare(args):
    rounds = args.benchmarks / "round-entry"
    combined = movement(args)
    judge, plan, prior, book, player = inputs(args, combined)
    from evidence import Recordings
    from panel import digest, read

    restored = run_path(str(rounds / "tap-response/compare.py"))["restored"]
    harness = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))
    sys.path.insert(0, str(args.source))
    archive = Recordings(args.benchmarks)
    games = {}
    with TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve() / "server"
        with harness["server"](args.source, args.kit, book, stage) as (client, _):
            judge.installed(stage, player)
            for name in plan["names"]:
                print("Replaying", name, file=sys.stderr, flush=True)
                with TemporaryDirectory(dir=tmp) as dest:
                    games[name] = game(args, combined, judge, archive, restored, plan["games"][name],
                                       prior["games"][name], player, client, Path(dest))
            judge.installed(stage, player)

    if args.reference:
        reference = read(args.reference)
        for name, row in games.items():
            latency = reference["games"][name]["replay"]["latency"]
            combined["deadline"](latency)
            row["replay"]["latency"] = latency
    totals = Counter()
    for row in games.values():
        old, new = row["parent"]["60"]["points"], row["scores"]["60"]["points"]
        totals.update(replayed=row["replay"]["matched"], pictures=row["pictures"], receipts=row["receipts"],
                      invalid=row["source"]["invalid"], fresh=int(row["fresh"]), reused=int(not row["fresh"]),
                      wins=int(new > old), ties=int(new == old), losses=int(new < old), scored=int(new > 0))
    totals["maximum_ms"] = max(row["replay"]["latency"]["maximum_ms"] for row in games.values())
    changed = {name for name, row in games.items() if row["fresh"]}
    hit = all(games[name]["scores"]["60"]["points"] >= goal for name, goal in TARGETS.items())
    report = dict(registrations=plan["registrations"], panel=PANEL, previous=prior["notebook"],
                  build=digest(args.candidate / "build.json"), notebook=player["notebook"],
                  totals=dict(totals), targets=TARGETS, score_targets_met=hit and changed == TARGETS.keys(),
                  games=games)
    if args.reference:
        assert report == reference
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "build", "candidate", "results"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reference", type=Path, help="Recheck a report and retain its verified replay timings")
    mode.add_argument("--play", dest="scratch", type=lambda path: Path(path).resolve(),
                      help="Record the candidate's two changed SDK minutes using this scratch directory")
    parser.add_argument("--retry-invalid", action="store_true", help="Retry an invalid capture in --play mode")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    if args.scratch:
        play(args)
    else:
        if args.retry_invalid:
            parser.error("--retry-invalid requires --play")
        result = compare(args)
        print(json.dumps(result, indent=2, allow_nan=False))
        if not result["score_targets_met"]:
            raise SystemExit("The familiar action or score targets were missed")
