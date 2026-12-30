"""Pack or verify the landing study, including the original revision 47 ten-minute camera."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace


capture = run_path(str(Path(__file__).with_name("capture.py")))
DELAYS, ROLES, ISSUED, REGISTRATION, PRIOR = (capture[key] for key in
                                             ("DELAYS", "ROLES", "ISSUED", "REGISTRATION", "PRIOR"))
read, digest, camera, inputs, ticks = (capture[key] for key in ("read", "digest", "camera", "inputs", "ticks"))


def original(args, delay, role):
    source = args.out / "scratch" / str(delay) / role
    assert read(source / "inputs.json") == inputs(args, delay, role)
    valid = read(source / "valid.json")
    attempt = valid["attempt"]
    assert type(attempt) is int and attempt > 0
    failures = []
    for number in range(1, attempt):
        report = read(source / f"{number}.failed.json")
        assert report == args.failure(source / str(number), number, role, report["reason"], args.judge)
        failures.append(report)
    assert not any(int(path.name.split(".")[0]) > attempt for path in source.glob("[0-9]*"))
    assert not (source / f"{attempt}.failed.json").exists()
    folder = source / str(attempt)
    args.judge.installed(folder / "notebook", args.players[role])
    return folder, valid["recorded"], failures


def verify(args, delay, role):
    packing = args.mode == "pack"
    output = args.out / "episodes" / str(delay)
    report = output / (role + ".json")
    target, roles = camera(args.benchmarks, output.parent, delay, role)
    archived = delay == 0 and role == "parent"
    if packing:
        output.mkdir(parents=True, exist_ok=True)
    else:
        previous = read(report)
    reader = args.tools.reader
    with TemporaryDirectory(dir=output if packing else None) as tmp:
        root = Path(tmp)
        path = target
        if archived:
            old = read(target.with_name("candidate.json"), PRIOR)
            assert old["registration"] == REGISTRATION and old["role"] == "candidate" and not old["invalid"]
            meta, invalid = old["archive"], []
        elif packing:
            folder, recorded, invalid = original(args, delay, role)
            path = root / "camera.tar.xz"
            meta = reader.pack({role: folder}, path)
        else:
            meta, invalid, recorded = (previous[key] for key in ("archive", "invalid", "recorded"))
        assert meta["roles"] == 1 and meta["bytes"] == path.stat().st_size and meta["sha256"] == digest(path)
        assert reader.restore(path, roles, root / "camera") == meta["pictures"]
        folder = root / "camera" / roles[0]
        card = capture["measure"](args, folder, delay, role)
        assert card["distinct"] == meta["pictures"]
        if not archived:
            assert card == recorded, "Regraded recording differs from original"
        runtime = SimpleNamespace(benchmarks=args.benchmarks, source=args.source, kit=args.kit,
                                  notebook=args.books[role], pin=args.pins[role])
        replay = args.tools.replay(runtime, args.judge, folder, card, args.players[role], root / "notebook", ticks(delay))
        if archived:
            assert replay == old["replay"]
        result = dict(**inputs(args, delay, role), archive=meta, archive_role=roles[0],
                      prior_report=PRIOR if archived else None, recorded=card, replay=replay, invalid=invalid)
        if packing:
            if not archived:
                try:
                    target.hardlink_to(path)
                except FileExistsError:
                    assert digest(target) == meta["sha256"], target
            args.save(report, result)
        else:
            assert result == previous, report
    return result


def ledger(reader, path, role, card, delay):
    """Match controls and pictures on the organizer's frame numbers, including sampled history."""
    data = {}
    with tarfile.open(reader.regular(path), "r:xz") as archive:
        for name in reader.files:
            raw = reader.take(archive, f"{role}/{name}")
            assert sha256(raw).hexdigest() == card["evidence"][name]
            data[name] = raw
    turns = map(json.loads, data["turns.jsonl"].splitlines())
    requests = map(json.loads, data["camera-requests.jsonl"].splitlines())
    pictures, actions = {}, {}
    for tick, turn, request, packet in zip(ticks(delay), turns, requests, json.loads(data["pictures.json"]), strict=True):
        assert turn["frame"] == request["frame"] == packet["frame"] == tick
        actions[tick] = [turn["tool"], turn["params"]]
        for seconds, key in request["history"] + packet["recent"]:
            frame = round(seconds * 20)
            assert frame not in pictures
            pictures[frame] = key
        if tick == capture["delivery_frame"](delay):
            assert card["at_handoff"] == dict(action=actions[ISSUED], receipt=turn["previous"])
    assert len(pictures) == card["pictures"] and len(actions) == card["steps"]
    for score in card["scores"].values():
        frame = score["frame"]
        assert [pictures[frame - 1], pictures[frame]] == score["jpegs"]
    return card, pictures, actions


def pair(args, delay, totals):
    arms, live = {}, {}
    episodes = args.out / "episodes"
    for role in ROLES:
        report = episodes / str(delay) / (role + ".json")
        result = read(report)
        assert all(result[k] == v for k, v in inputs(args, delay, role).items())
        path, roles = camera(args.benchmarks, episodes, delay, role)
        assert result["archive_role"] == roles[0] and digest(path) == result["archive"]["sha256"]
        card, replay = result["recorded"], result["replay"]
        assert card["seed"] == result["seed"] and card["notebook"] == replay["notebook"] == args.pins[role]
        assert card["steps"] == replay["matching"] == len(ticks(delay))
        assert card["receipts"] == card["steps"] - 1 and card["ordered_requests"] == replay["ordered_requests"]
        if delay == 0 and role == "parent":
            old = read(path.with_name("candidate.json"), PRIOR)
            assert result["prior_report"] == PRIOR and result["archive"] == old["archive"]
            assert replay == old["replay"] and card["scores"]["600"]["points"] == 441
        arms[role] = ledger(args.tools.reader, path, roles[0], card, delay)
        totals.update({key: card[key] for key in ("steps", "receipts", "pictures")})
        totals["replayed"] += replay["matching"]
        totals["minutes"] += result["seconds"] // 60
        totals["invalid_attempts"] += len(result["invalid"])
        for number, failure in enumerate(result["invalid"], 1):
            assert failure["attempt"] == number and failure["role"] == role
            clock = failure.get("clock", {})
            totals["attempts_with_input_errors"] += int(any(clock.get(k) for k in ("agent_errors", "refused", "dropped")))
        scores = {key: card["scores"][key] for key in ("60", "600") if int(key) <= result["seconds"]}
        live[role] = dict(report=digest(report), archive=result["archive"], archive_role=roles[0],
                          invalid=result["invalid"], steps=card["steps"], receipts=card["receipts"],
                          calls=card["calls"], at_handoff=card["at_handoff"], relay_ms=card["relay_ms"],
                          points={key: score["points"] for key, score in scores.items()},
                          witnesses={key: dict(frame=s["frame"], jpegs=s["jpegs"]) for key, s in scores.items()})
    comparison = args.compare(arms["parent"], arms["candidate"])
    difference = {key: value - live["parent"]["points"][key] for key, value in live["candidate"]["points"].items()}
    return dict(delay_ms=delay, seconds=result["seconds"], issued=ISSUED, delivery=result["delivery"],
                seed=result["seed"], live=live, comparison=comparison, candidate_minus_parent=difference)


def summary(args):
    totals = Counter(attempts_with_input_errors=0)
    pairs = [pair(args, delay, totals) for delay in DELAYS]
    outcomes = dict(wins=0, ties=0, losses=0)
    for item in pairs:
        delta = item["candidate_minus_parent"]["60"]
        outcomes["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
    assert totals["steps"] == totals["replayed"] == 8370 and totals["receipts"] == 8360 and totals["minutes"] == 28
    targets = dict(minimum_600=552, minimum_short_wins=3, maximum_short_losses=1)
    score = pairs[0]["live"]["candidate"]["points"]["600"]
    met = (score >= targets["minimum_600"] and outcomes["wins"] >= targets["minimum_short_wins"]
           and outcomes["losses"] <= targets["maximum_short_losses"])
    passed = met and totals["attempts_with_input_errors"] == 0
    result = dict(game=capture["GAME"], registration=REGISTRATION, players=args.pins, pairs=pairs,
                  totals=dict(totals), outcomes=outcomes, targets=targets, score_target_met=met, panel_passed=passed)
    path = args.out / "episodes/summary.json"
    if args.mode == "check":
        assert read(path) == result
    else:
        args.save(path, result)
    return result


def main(args):
    if args.role:
        return verify(args, args.delay, args.role)
    if args.mode != "summary":
        for delay in DELAYS:
            for role in ROLES:
                verify(args, delay, role)
    return summary(args)


if __name__ == "__main__":
    print(json.dumps(main(capture["arguments"](live=True)), indent=2, allow_nan=False))
