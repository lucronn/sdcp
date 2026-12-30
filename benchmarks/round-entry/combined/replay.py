"""Replay one packaged notebook on the twelve registered one-key games."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HISTORY = {
    "score-feedback/repeat.json": "80037214a2264acef7a9c525c3c76e25654d5b1d2349d4df6c8a5a407b70f633",
    "score-feedback/summary.json": "f154c7ccc338b4a56acb2eb59dc48faaab668c76e836bdcf668b24f62927e05f",
    "tap-response/compare.json": "72c5b776046e6f1023ab16e3be973a8230e4693344d7341c9586bfb58cffe351",
    "rising-score/experiment.json": "c49cd2178d8317abdfc1fad9b53b2ec651f3bd45875c8f88ab9ad0ac8316b02f",
}
EXPERIMENTS = {"forfour": ("turn", "tap-response", "compare.json"),
               "rolfrg": ("rise", "rising-score", "experiment.json")}
FLOATER = "f2d5c9e60921777141194f8b6c6f38e4cf19ae3a4cf381b7fc4924aef134ded1"


def panel(args):
    """Supply both pinned draws to the recorder and the replay judge."""
    rounds = args.benchmarks / "round-entry"
    sys.path[:0] = [str(rounds / name) for name in ("tap-response", "rising-score")]
    from board_trial import inputs
    from trial import TAP_DRAW

    judge, first, player = inputs(args)
    from panel import digest, read
    from rematch import PREVIOUS

    earlier = rounds / "one-key"
    later = rounds / "score-feedback"
    assert digest(later / "registration.json") == TAP_DRAW
    second = read(later / "registration.json")
    assert digest(later / "freeze.json") == second["freeze"]
    original = read(earlier / "freeze.json")
    frozen = read(later / "freeze.json")
    assert frozen["previous"] == PREVIOUS and frozen["prior_lock"] == first["freeze"]
    assert digest(args.source / "practice_notebook.py") == original["practice"]
    for root, pins in ((args.benchmarks, original["readers"]), (earlier, original["scorer"]),
                       (earlier, frozen["reuse"]), (later, frozen["code"])):
        assert all(digest(root / path) == pin for path, pin in pins.items()), root
    sdk = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))["sdk"]
    assert sdk(args.kit) == original["sdk"] == frozen["sdk"]
    names = first["names"] + second["names"]
    games = first["games"] | second["games"]
    assert len(games) == 12 and names == list(games)
    registrations = {"one-key": PREVIOUS, "score-feedback": TAP_DRAW}
    return judge, dict(names=names, games=games, registrations=registrations), player


def trajectory(args, judge, archive, case, dest, restored):
    """Load the R29 baseline and the complete recording to test, before sending any requests."""
    from experiment import previous
    from panel import digest, read
    from trial import TAP_DRAW

    rounds = args.benchmarks / "round-entry"
    feedback = rounds / "score-feedback"
    name = case["game"]
    draw = "r29" in case["order"]
    folder = feedback / ("games" if draw else "rematch") / name
    manifest = folder / "result.json"
    parent_pin = digest(manifest)
    result = read(manifest)
    assert result["game"] == name
    if draw:
        log = read(feedback / "summary.json")["games"][name]
        assert log["result"] == parent_pin and log["replay"] == digest(folder / "replay.json")
        assert result["registration"] == TAP_DRAW and result["order"] == case["order"]
        assert result["archive"]["bytes"] == (folder / "pictures.tar.xz").stat().st_size
        metadata = result
    else:
        assert result["previous"] == digest(rounds / "one-key/games" / name / "result.json")
        metadata = read(folder / "capture.json")
    before, _, _ = previous(args, judge, archive, case, dest, restored)
    role, selected = "r29", before
    location = str(manifest.relative_to(rounds))
    if name == "antlion" and args.variant == "movement":
        role = "r28"
        player = read(feedback / "freeze.json")["players"][role]
        selected = judge.measure(dest / role, case, role, player)
        assert selected[0] == result["players"][role]
    elif name in EXPERIMENTS or name == "floater":
        if name in EXPERIMENTS:
            role, branch, report = EXPERIMENTS[name]
            record = read(rounds / branch / report)
            manifest = rounds / branch / "recordings" / name / "capture.json"
            assert record["games"][name]["capture"] == digest(manifest)
            location = str(manifest.relative_to(rounds))
        else:
            role = "combined"
            manifest = args.recordings / name / "capture.json"
            assert digest(manifest) == FLOATER
            location = f"combined/recordings/{name}/capture.json"
        metadata = read(manifest)
        selected = restored(judge, archive, case, manifest.parent, role, dest, metadata["player"])
    source = dict(path=location, role=role, sha256=digest(manifest), archive=metadata["archive"]["sha256"],
                  notebook=selected[0]["notebook"], invalid=len(metadata["invalid"]))
    return parent_pin, before, selected, source


def deadline(latency):
    if latency["at_least_200_ms"] != 0 or not 0 <= latency["median_ms"] <= latency["maximum_ms"] < 200:
        raise ValueError(f"Invalid replay timing: {latency}")


def game(args, judge, archive, case, dest, restored, client):
    from experiment import first_change
    from registry import encoded
    from regrade import prefix
    from verify import replay

    parent_pin, before, selected, source = trajectory(args, judge, archive, case, dest, restored)
    card, _, actions = selected
    paired = prefix(before, selected)
    first_picture = first_change(before, selected)
    assert first_picture is None or first_picture > paired["matched_pictures"]
    if paired["first_difference"] is not None:
        index = paired["first_difference"] // 4 - 1
        paired.update(before=before[2][index], after=actions[index])
    answer = replay(client, judge, dest / source["role"], card)
    assert answer["matched"] == card["steps"] == 299 and card["pictures"] == 1196 and card["receipts"] == 298
    deadline(answer["latency"])
    print(case["game"], source["role"], paired["first_difference"], first_picture,
          card["scores"]["30"]["points"], card["scores"]["60"]["points"], answer["latency"],
          file=sys.stderr, flush=True)
    return dict(source=source, parent_result=parent_pin, parent=before[0]["scores"],
                original_requests=before[0]["ordered_requests"], paired=paired, first_picture=first_picture,
                scores=card["scores"], pictures=card["pictures"], receipts=card["receipts"],
                calls=card["calls"], actions_sha256=encoded(actions), live_ms=card["relay_ms"], replay=answer)


def compare(args):
    judge, plan, release = panel(args)
    from evidence import Recordings
    from panel import digest, read

    rounds = args.benchmarks / "round-entry"
    for path, pin in HISTORY.items():
        assert digest(rounds / path) == pin, path
    # The SDK reader also loads a different module named compare.
    restored = run_path(str(rounds / "tap-response/compare.py"))["restored"]
    harness = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))
    book = args.build / "sdcp-contest.ipynb"
    player = release
    if args.returned:
        hosted = harness["verify_notebooks"](book, args.returned, args.returned.with_name("hosted.json"))
        assert hosted["is_private"] and not any(hosted["enable_" + k] for k in ("gpu", "tpu", "internet"))
        book = args.returned
        player = judge.identity(book)
        assert player["modules"] == release["modules"]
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
                    games[name] = game(args, judge, archive, plan["games"][name], Path(dest), restored, client)
            judge.installed(stage, player)

    if args.reference:
        reference = read(args.reference)
        assert reference["notebook"] == player["notebook"]
        for name, row in games.items():
            retained = reference["games"][name]["replay"]["latency"]
            deadline(retained)
            row["replay"]["latency"] = retained
    totals = Counter()
    for row in games.values():
        old, new = row["parent"]["60"]["points"], row["scores"]["60"]["points"]
        totals.update(replayed=row["replay"]["matched"], pictures=row["pictures"], receipts=row["receipts"],
                      invalid=row["source"]["invalid"], changed=int(row["paired"]["first_difference"] is not None),
                      wins=int(new > old), ties=int(new == old), losses=int(new < old), scored=int(new > 0))
    totals["maximum_ms"] = max(row["replay"]["latency"]["maximum_ms"] for row in games.values())
    targets = {"forfour": 49, "rolfrg": 460}
    if args.variant == "movement":
        targets["antlion"] = 27
    hit = all(games[name]["scores"]["60"]["points"] >= goal for name, goal in targets.items())
    report = dict(variant=args.variant, registrations=plan["registrations"], build=digest(args.build / "build.json"),
                  release=release["notebook"], notebook=player["notebook"], totals=dict(totals),
                  score_targets_met=hit and totals["losses"] == 0, games=games)
    if args.reference:
        assert report == reference
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "build", "recordings"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    parser.add_argument("--variant", choices=("control", "movement"), required=True)
    parser.add_argument("--returned", type=lambda path: Path(path).resolve(),
                        help="Replay the private download beside its hosted.json receipt")
    parser.add_argument("--reference", type=Path, help="Recheck this notebook and retain the original timings")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    result = compare(parser.parse_args())
    print(json.dumps(result, indent=2, allow_nan=False))
    if not result["score_targets_met"]:
        raise SystemExit("The 60-second score targets were missed")
