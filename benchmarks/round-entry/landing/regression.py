"""Check both control formats on the previous panel and on the new landing cameras."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


R47 = "a39fb69b3b03564b8a7904dbcfefa98b1063be13a95d2f6f74a63de042e98dd5"
EQUIVALENCE = "224213f6d3da52a98219e05d66abb05783d35631891ecd33d0fa67a5849c67ff"
REFERENCE = "2b4df2aab6f71724f001e35cbb84287b23b2f391efc8c20855f592dfed5b97ca"
GAME = "jujump"
DELAYS = (0, 250, 450, 650, 850)


def checked_script(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin, path
    return run_path(str(path))


def cameras(args, opening, reference):
    """Select candidate recordings only. The ordinary landing arm is the full ten minutes."""
    path = args.episodes / "summary.json"
    plan = opening["pinned"](args.benchmarks / "round-entry/named-controls/registration.json",
                             reference["registration"])
    if args.prior:
        panel = opening["pinned"](path, reference["summary"])
        assert panel["players"]["candidate"] == R47 and plan["freeze"] == panel["freeze"]
        assert set(plan["names"]) == set(panel["games"]) == set(reference["games"])
        for name in plan["names"]:
            case = plan["games"][name]
            yield name, 0, case, panel["games"][name]["live"]["candidate"]
    else:
        panel = opening["read"](path)
        assert panel["players"] == dict(parent=R47, candidate=args.pin)
        assert panel["registration"] == reference["registration"]
        for delay, row in zip(DELAYS, panel["pairs"], strict=True):
            seconds = 60 if delay else 600
            assert row["delay_ms"] == delay and row["seconds"] == seconds
            yield str(delay), delay, dict(plan["games"][GAME], seconds=seconds), row["live"]["candidate"]


def unchanged(compare, opening, turns, case, card):
    """The earlier comparison checks physical equivalence. Also require exact reply parameters."""
    written = None

    def exact_step(player, request, text):
        nonlocal written
        action = opening["step"](player, request, text)
        if text == case["registry"]["controls"]:
            written = action
        else:
            assert action == written, (case["game"], request[0]["frame"], written, action)
        return action

    return compare(dict(opening, step=exact_step), turns, case, card)


def jump(opening, turns, case, card, delay):
    """Stop both players at the first unsupported action. Still verify every archived request."""
    from agent import Agent
    from gga.protocol import ToolSpec

    written, labelled = Agent(), Agent()
    text, other = case["registry"]["controls"], case["labelled_controls"]
    assert text != other and text.partition("\n")[0] == other.partition("\n")[0]
    step, physical = opening["step"], opening["physical"]
    first = change = None
    matched = presses = replayed = 0
    wires = sha256()
    for index, (turn, wire, packet, catalog, _) in enumerate(turns, 1):
        frame = packet["frame"]
        # Each elapsed 200 ms removes one decision point after the frame 44 reply.
        expected = 4 * index
        if expected > 44:
            expected += 4 * (delay // 200)
        assert frame == expected and packet["info"]["controls"] == text
        assert packet["info"]["description"] == case["registry"]["description"]
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        if first or change:
            continue
        request = packet, [ToolSpec(**item) for item in catalog]
        recorded = [turn["tool"], turn["params"]]
        actual = step(written, request, text)
        alternate = step(labelled, request, other)
        replayed += 1
        assert physical(recorded) >= 0 and physical(actual) >= 0 and physical(alternate) >= 0
        if physical(actual) != physical(recorded):
            change = dict(frame=frame, recorded=recorded, written=actual, labelled=alternate)
        if physical(actual) != physical(alternate):
            first = dict(frame=frame, written=actual, labelled=alternate)
        else:
            matched += 1
            presses += int(actual[0] == "press_key")
    assert index == card["steps"] and wires.hexdigest() == card["ordered_requests"]
    return dict(written=text, labelled=other, ordered_requests=wires.hexdigest(), replayed=replayed,
                matched=matched, matched_presses=presses, first_difference=first,
                camera_prefix=replayed - int(bool(first or change)), first_camera_change=change)


def audit(args):
    rounds = args.benchmarks / "round-entry"
    previous = rounds / "named-controls"
    old = checked_script(previous / "equivalence.py", EQUIVALENCE)
    wording = checked_script(rounds / "flight-time/wording.py", old["WORDING"])
    opening = checked_script(rounds / "single-opening/opening.py", wording["OPENING"])
    turns = checked_script(args.benchmarks / "unfamiliar-paddle/camera_replay.py", wording["CAMERA"])["camera_turns"]
    reference = opening["pinned"](previous / "equivalence.json", REFERENCE)
    assert reference["passed"] and reference["notebook"] == R47
    opening["installed"](args)
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    reader = Recordings(args.benchmarks)
    serialize = partial(Client.serialize_request, None)
    owner = R47 if args.prior else args.pin
    results = {}
    passed = True
    for label, delay, case, row in cameras(args, opening, reference):
        folder = args.episodes / label
        report = opening["pinned"](folder / "candidate.json", row["report"])
        name = case["game"]
        assert report["registration"] == reference["registration"] and report["game"] == name
        assert report["role"] == "candidate" and report["seed"] == case["seed"]
        assert report["seconds"] == case["seconds"] and (args.prior or report["delay_ms"] == delay)
        card, replay, archive = report["recorded"], report["replay"], report["archive"]
        assert card["notebook"] == replay["notebook"] == report["notebook"] == owner
        assert card["ordered_requests"] == replay["ordered_requests"]
        assert card["steps"] == replay["matching"] == row["steps"] == case["seconds"] * 5 - 1 - delay // 200
        path = folder / "candidate.tar.xz"
        assert archive == row["archive"] and archive["roles"] == 1 and path.stat().st_size == archive["bytes"]
        assert opening["digest"](path) == archive["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(path, ["candidate"], root) == archive["pictures"]
            source = root / "candidate"
            opening["panel"]["verify_files"](source, card["evidence"])
            stream = turns(source, card["steps"], serialize)
            if name == GAME:
                result = jump(opening, stream, case, card, delay)
                changed = result["first_camera_change"] is not None
                passed &= changed == (args.prior and args.pin != R47)
            else:
                result = unchanged(old["compare"], opening, stream, case, card)
            if args.prior and (name != GAME or args.pin == R47):
                passed &= all(result[key] == value for key, value in reference["games"][name].items())
        passed &= result["matched"] == result["replayed"]
        results[label] = dict(report=row["report"], camera_requests=card["steps"], **result)
        print(label, result["matched"], result.get("first_camera_change"), result["first_difference"],
              file=sys.stderr, flush=True)
    total = sum(row["camera_requests"] for row in results.values())
    assert total == (7194 if args.prior else 4185)
    return dict(notebook=args.pin, camera_notebook=owner, summary=opening["digest"](args.episodes / "summary.json"),
                registration=reference["registration"], prior=args.prior, camera_requests=total,
                replayed=sum(row["replayed"] for row in results.values()),
                matched=sum(row["matched"] for row in results.values()), trials=results, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("episodes", type=lambda p: Path(p).resolve())
    cli.add_argument("--prior", action="store_true", help="Replay the six named-controls candidate recordings")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    result = audit(cli.parse_args())
    print(json.dumps(result, indent=2, allow_nan=False))
    if not result["passed"]:
        sys.exit("Unexpected camera or control divergence. See the individual trials.")
