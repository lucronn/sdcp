"""Regrade the sixteen revision 32 minutes and test a single change to each restart sentence."""
from argparse import ArgumentParser, Namespace
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


COMPARISON = "3758a2e4c46324bde66e1b71d07eebd8943ea3ab22c83121ab04f1754370b1b7"
REMATCH = "aerialbar"
ORIGINAL = "Press Space to start or retry after game over."
ALTERNATE = "Press Space to start, and again after dying."
TIMED = ("previous_replay", "previous_wording", "prefix_replay", "replay", "wording")


def baseline(args):
    rounds = args.benchmarks / "round-entry"
    release = rounds / "release-label"
    transfer = rounds / "paired-controls/transfer"
    reader = run_path(str(release / "compare.py"))
    paths = Namespace(**(vars(args) | dict(transfer=transfer, results=release / "recordings")))
    previous = reader["Comparison"](paths)
    from panel import digest, read

    assert digest(release / "comparison.json") == COMPARISON, "Changed revision 32 results"
    report = read(release / "comparison.json")
    assert report["notebook"] == previous.player["notebook"], "Wrong revision 32 notebook"
    assert report["build"] == digest(args.r32 / "build.json") == digest(release / "build.json")
    assert report["transfer"] == digest(transfer / "summary.json"), "Changed first-attempt scores"
    assert list(report["games"]) == previous.known["names"] + previous.plan["names"]
    return previous, report, read(transfer / "summary.json")


def candidate(args, previous):
    from panel import digest, read

    book = args.r33 / "sdcp-contest.ipynb"
    player = previous.judge.identity(book)
    build = read(args.r33 / "build.json")
    assert build["previous"] == previous.player["notebook"], "Expected revision 32 as parent"
    assert build["patches"] == read(args.r32 / "build.json")["patches"] | {
        "restart.patch": digest(Path(__file__).with_name("restart.patch"))
    }, "The patch list differs from the revision 33 build"
    assert player == dict(notebook=build["notebook"], modules=build["files"]), "Wrong packaged cells"
    files = player["modules"]
    prior = previous.player["modules"]
    assert files.keys() == prior.keys(), "Packaged module list differs from revision 32"
    assert {key for key in files if files[key] != prior[key]} == {"agent.py"}, "Expected only the agent patch"
    assert not read(args.r33 / "imports.json")["errors"], "Revision 33 imports failed"
    for name, pin in files.items():
        assert digest(args.r33 / "modules" / name) == pin, name
    return book, player


def play(args, previous, report, summary, player):
    from board_trial import record
    from registry import encoded

    with TemporaryDirectory() as tmp:
        grade, source, timer = previous.registered(REMATCH, Path(tmp), summary)
        card, _, actions = grade
        row = report["games"][REMATCH]
        assert source == row["source"] and timer == row["timer"], "Wrong AERIALBAR recording"
        assert card["scores"] == row["scores"], "Original AERIALBAR grades changed"
        assert encoded(actions) == row["actions_sha256"], "Original AERIALBAR commands changed"
        assert card["ordered_requests"] == row["replay"]["requests"] and row["replay"]["matched"] == 299, (
            "AERIALBAR requests differ from the installed revision 32 replay")
        previous.deadline(row["replay"]["latency"])
    options = Namespace(**vars(args), build=args.r33, names=[REMATCH])
    record(options, previous.judge, previous.plan, player, "r33")


def effect(action):
    """The SDK delivers an omitted Space duration as its default press."""
    from gga.inputs import DEFAULT_HOLD_MS

    tool, params = action
    if tool == "press_key" and params.get("key") == "Space":
        return [tool, {"hold_ms": DEFAULT_HOLD_MS, **params}]
    return action


def probe(client, judge, folder, *, rephrase=True, compare_effects=False):
    """Stop when the next archived receipt would describe a different input."""
    from kaggle_evaluation.gga_gateway import _parse_action

    wires = sha256()
    durations = []
    change = dict(first_difference=None)
    first_exact = None
    for turn, context, obs, tools, request in judge.camera(folder, 299, client.serialize_request):
        frame = obs["frame"]
        if rephrase:
            controls = obs["info"]["controls"]
            assert controls.count(ORIGINAL) == 1, f"Expected one restart sentence on frame {frame}"
            info = dict(obs["info"], controls=controls.replace(ORIGINAL, ALTERNATE))
            request = client.serialize_request("predict", {"observation": dict(obs, info=info), "tools": tools})
            wire = sha256(request.SerializeToString(deterministic=True)).digest()
            assert wire.hex() != context["wire_sha256"], f"Unchanged wording on frame {frame}"
        else:
            wire = bytes.fromhex(context["wire_sha256"])
        wires.update(wire)
        start = perf_counter_ns()
        reply = client.send("predict", request)
        durations.append(perf_counter_ns() - start)
        if (not isinstance(reply, dict) or not isinstance(reply.get("tool"), str)
                or not isinstance(reply.get("params"), dict) or (reply.get("meta") or {}).get("error")):
            raise ValueError(f"Invalid SDK reply on frame {frame}")
        tool, params = _parse_action(reply)
        observed = [tool, judge.validate(tool, params, 640, 400)]
        recorded = [turn["tool"], turn["params"]]
        if observed == recorded:
            continue
        if compare_effects:
            if first_exact is None:
                first_exact = dict(frame=frame, before=recorded, after=observed)
            recorded, observed = effect(recorded), effect(observed)
            if observed == recorded:
                continue
        change = dict(first_difference=frame, before=recorded, after=observed)
        break
    if compare_effects:
        change["first_exact"] = first_exact
    latency = dict(median_ms=round(median(durations) / 1e6, 3), maximum_ms=round(max(durations) / 1e6, 3),
                   at_least_200_ms=sum(t >= 200_000_000 for t in durations))
    return dict(requests=wires.hexdigest(), replies=len(durations), latency=latency, **change)


def rematch(args, previous, player, client, dest, row):
    from experiment import first_change
    from panel import digest, read
    from registry import encoded
    from regrade import prefix

    case = previous.plan["games"][REMATCH]
    role = row["source"]["role"]
    before = previous.judge.measure(dest / role, case, role, previous.players[role])
    folder = args.results / REMATCH
    fresh = previous.restored(previous.judge, previous.archive, case, folder, "r33", dest, player)
    card, _, actions = fresh
    assert card["steps"] == 299 and card["receipts"] == 298 and card["pictures"] == 1196, "Incomplete rematch"
    paired = prefix(before, fresh)
    split = first_change(before, fresh)
    assert split is None or split > paired["matched_pictures"], "Picture changed before input delivery"
    check = probe(client, previous.judge, dest / role, rephrase=False)
    if paired["first_difference"] is not None:
        index = paired["first_difference"] // 4 - 1
        paired.update(before=before[2][index], after=actions[index])
    assert all(check[k] == v for k, v in paired.items() if k != "matched_pictures"), (paired, check)
    manifest = folder / "capture.json"
    capture = read(manifest)
    source = dict(path=f"restart-phrases/recordings/{REMATCH}/capture.json", role="r33", sha256=digest(manifest),
                  archive=capture["archive"]["sha256"], notebook=player["notebook"], invalid=len(capture["invalid"]))
    row.update(source=source, fresh=True, scores=card["scores"], paired=paired, first_picture=split,
               calls=card["calls"], actions_sha256=encoded(actions), live_ms=card["relay_ms"], prefix_replay=check)
    return card


def game(args, previous, summary, player, name, expected, old, client, dest):
    from verify import replay

    if name in previous.known["games"]:
        row = previous.familiar_game(name, dest, old)
    else:
        row = previous.transfer_game(name, dest, old, summary)
    previous.deadline(expected["replay"]["latency"])
    assert row == dict(expected, replay=dict(expected["replay"], latency=row["replay"]["latency"])), (
        f"{name}: revision 32 regrade or replay differs from the pinned report")
    original = row["replay"]
    folder = dest / row["source"]["role"]
    row.update(previous_replay=original, previous_wording=probe(old, previous.judge, folder, compare_effects=True),
               parent=expected["scores"], parent_source=expected["source"], original_requests=original["requests"],
               fresh=False, paired=dict(first_difference=None, matched_pictures=1196), first_picture=None)
    if name == REMATCH:
        card = rematch(args, previous, player, client, dest, row)
        folder = dest / "r33"
    else:
        card = dict(steps=original["matched"], ordered_requests=original["requests"])
    row["replay"] = replay(client, previous.judge, folder, card)
    row["wording"] = probe(client, previous.judge, folder)
    for key in TIMED:
        if key in row:
            previous.deadline(row[key]["latency"])
    assert row["wording"]["first_difference"] is None, (
        f"{name}: revision 33 changed its action under the alternate wording: {row['wording']}")
    assert row["replay"]["matched"] == row["wording"]["replies"] == 299, f"{name}: incomplete wording replay"
    print(name, "R33", row["scores"]["30"]["points"], row["scores"]["60"]["points"],
          "R32 first changed input", row["previous_wording"]["first_difference"], "R33 maxima",
          row["replay"]["latency"]["maximum_ms"], row["wording"]["latency"]["maximum_ms"],
          file=sys.stderr, flush=True)
    return row


def compare(args, previous, report, summary, book, player):
    from panel import digest, read

    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    sys.path.insert(0, str(args.source))
    games = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with (server(args.source, args.kit, previous.book, root / "r32") as (old, _),
              server(args.source, args.kit, book, root / "r33") as (client, _)):
            previous.judge.installed(root / "r32", previous.player)
            previous.judge.installed(root / "r33", player)
            for name, expected in report["games"].items():
                print("Replaying", name, file=sys.stderr, flush=True)
                with TemporaryDirectory(dir=root) as dest:
                    try:
                        games[name] = game(args, previous, summary, player, name, expected, old, client, Path(dest))
                    except Exception as exc:
                        exc.add_note(f"Checking the registered {name} minute")
                        raise
            previous.judge.installed(root / "r32", previous.player)
            previous.judge.installed(root / "r33", player)

    if args.reference:
        reference = read(args.reference)
        for name, row in games.items():
            for key in TIMED:
                if key in row:
                    retained = reference["games"][name][key]["latency"]
                    previous.deadline(retained)
                    row[key]["latency"] = retained
    totals = Counter()
    for row in games.values():
        first = row["previous_wording"]["first_difference"]
        exact = row["previous_wording"]["first_exact"]
        totals.update(replayed=row["replay"]["matched"], equivalent=row["wording"]["replies"],
                      previous_replayed=row["previous_replay"]["matched"],
                      previous_first_action_changes=int(first == 4),
                      previous_exact_first_action_changes=int(exact is not None and exact["frame"] == 4),
                      previous_wording_changes=int(first is not None),
                      previous_wording_replies=row["previous_wording"]["replies"],
                      pictures=row["pictures"], receipts=row["receipts"], invalid=row["source"]["invalid"],
                      unchanged_replies=0 if row["fresh"] else row["replay"]["matched"],
                      fresh=int(row["fresh"]), reused=int(not row["fresh"]))
    for key, label in (("replay", "maximum_ms"), ("wording", "wording_maximum_ms"),
                       ("previous_replay", "previous_maximum_ms"), ("previous_wording", "previous_wording_maximum_ms")):
        totals[label] = max(row[key]["latency"]["maximum_ms"] for row in games.values())
    assert totals["previous_replayed"] == totals["replayed"] == totals["equivalent"] == 4784, totals
    assert totals["unchanged_replies"] == 4485 and totals["receipts"] == 4768 and totals["pictures"] == 19136, totals
    result = dict(comparison=COMPARISON, previous=previous.player["notebook"], notebook=player["notebook"],
                  build=digest(args.r33 / "build.json"), original=ORIGINAL, alternate=ALTERNATE, totals=dict(totals),
                  development_target_met=games[REMATCH]["scores"]["60"]["points"] > 0, games=games)
    if args.reference:
        assert result == reference, "Reproduction differs from the retained comparison"
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "r30", "r31", "r32", "r33", "results"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--reference", type=Path, help="Recheck a report and retain its verified timings")
    modes.add_argument("--play", dest="scratch", type=lambda path: Path(path).resolve(),
                       help="Record the AERIALBAR rematch after verifying the original archive")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    if args.retry_invalid and not args.scratch:
        parser.error("--retry-invalid requires --play")
    previous, report, summary = baseline(args)
    book, player = candidate(args, previous)
    if args.scratch:
        play(args, previous, report, summary, player)
    else:
        result = compare(args, previous, report, summary, book, player)
        print(json.dumps(result, indent=2, allow_nan=False))
