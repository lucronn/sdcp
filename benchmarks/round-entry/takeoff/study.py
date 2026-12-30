"""Record, verify and compare a frozen takeoff player against revision 48."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace


PARENT = "5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3"
MANIFEST = "ff6981a8e271c74084806fffa0b9c28362d8347c5c1fc4d578209de583a649fb"
SUMMARY = "dbdb20106853435ee56edc20c01d462577315e342e461705cc2e1f5c65572d5c"
CAPTURE = "e7c05e10471a8f763a67fa4994f093c55cd888db8e5d0fc8d5442e57a4713be5"
VERIFIER = "5750119ba15e49027d0e9e8e86ce0626e2454d7e042efca26c7fdf1a6c874c53"
KNOWN = (0, 250, 450, 650, 850)
EXTRA = (1050, 1250)
DELAYS = KNOWN + EXTRA
ROLES = ("parent", "candidate")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def setup(args):
    """Reuse the registered clock, scorer, recorder and sampled history checks."""
    base = args.benchmarks / "round-entry/landing"
    script = base / "capture.py"
    assert digest(script) == CAPTURE and digest(base / "live.py") == VERIFIER
    spec = spec_from_file_location("landing_capture", script)
    capture = module_from_spec(spec)
    spec.loader.exec_module(capture)
    assert capture.DELAYS == KNOWN and capture.ISSUED == 44
    capture.DELAYS = DELAYS
    args.ledger = run_path(str(base / "live.py"))["ledger"]
    args.pin48 = PARENT
    capture.setup(args)
    prior = capture.read(base / "episodes/summary.json", SUMMARY)
    assert prior["players"] == args.pins and prior["panel_passed"]
    args.history = {p["delay_ms"]: p["live"]["candidate"] for p in prior["pairs"]}
    assert tuple(args.history) == KNOWN
    args.base = base
    manifest = capture.read(base / "build.json", MANIFEST)
    assert manifest["notebook"] == PARENT
    args.parent = dict(notebook=PARENT, modules=manifest["files"])
    args.books = dict(parent=args.book48, candidate=args.book49)
    args.pins = dict(parent=PARENT, candidate=args.pin49)
    assert digest(args.book49) == args.pin49 and args.pin49 != PARENT
    if args.mode != "record":
        capture.load_judge(args)
    return capture


def archived(delay, role):
    return role == "parent" and delay in KNOWN


def source(args, delay, role):
    if archived(delay, role):
        return args.base / "episodes" / str(delay) / "candidate.tar.xz", "candidate"
    return args.out / "episodes" / str(delay) / (role + ".tar.xz"), role


def original(args, capture, delay, role):
    scratch = args.out / "scratch" / str(delay) / role
    assert capture.read(scratch / "inputs.json") == capture.inputs(args, delay, role)
    run = capture.read(scratch / "valid.json")
    attempt = run["attempt"]
    assert type(attempt) is int and attempt >= 1
    failures = []
    for n in range(1, attempt):
        item = capture.read(scratch / f"{n}.failed.json")
        assert item == args.failure(scratch / str(n), n, role, item["reason"], args.judge)
        failures.append(item)
    assert not (scratch / f"{attempt}.failed.json").exists()
    assert all(int(p.name.split(".")[0]) <= attempt for p in scratch.glob("[0-9]*"))
    folder = scratch / str(attempt)
    args.judge.installed(folder / "notebook", args.players[role])
    return folder, run["recorded"], failures


def verify(args, capture, delay, role):
    packing = args.mode == "pack"
    target, owner = source(args, delay, role)
    report = args.out / "episodes" / str(delay) / (role + ".json")
    if packing:
        report.parent.mkdir(parents=True, exist_ok=True)
    reader = args.tools.reader
    pin = None
    with TemporaryDirectory(dir=report.parent if packing else None) as tmp:
        root = Path(tmp)
        path = target
        if archived(delay, role):
            prior = args.history[delay]
            pin = prior["report"]
            old = capture.read(target.with_name("candidate.json"), pin)
            assert old["archive"] == prior["archive"] and not old["invalid"]
            meta, recorded, failures = old["archive"], old["recorded"], []
        elif packing:
            folder, recorded, failures = original(args, capture, delay, role)
            path = root / "camera.tar.xz"
            meta = reader.pack({role: folder}, path)
        else:
            doc = capture.read(report)
            meta, recorded, failures = doc["archive"], doc["recorded"], doc["invalid"]
        assert meta["roles"] == 1 and meta["bytes"] == path.stat().st_size
        assert meta["sha256"] == digest(path)
        assert reader.restore(path, [owner], root / "camera") == meta["pictures"]
        folder = root / "camera" / owner
        # The original ten-minute arm was recorded as a candidate.
        view = SimpleNamespace(**vars(args))
        view.players = {owner: args.players[role]}
        card = capture.measure(view, folder, delay, owner)
        assert card == recorded and card["distinct"] == meta["pictures"]
        runtime = SimpleNamespace(benchmarks=args.benchmarks, source=args.source, kit=args.kit,
                                  notebook=args.books[role], pin=args.pins[role])
        replay = args.tools.replay(runtime, args.judge, folder, card, args.players[role],
                                   root / "notebook", capture.ticks(delay))
        if pin:
            assert old["replay"] == replay
        result = dict(**capture.inputs(args, delay, role), prior_report=pin, archive_role=owner,
                      archive=meta, recorded=card, replay=replay, invalid=failures)
        if packing:
            if path != target:
                try:
                    target.hardlink_to(path)
                except FileExistsError:
                    assert digest(target) == meta["sha256"]
            args.save(report, result)
        else:
            assert result == capture.read(report), report
    return result


def pair(args, capture, delay, totals):
    arms, rows = {}, {}
    for role in ROLES:
        report = args.out / "episodes" / str(delay) / (role + ".json")
        result = capture.read(report)
        assert all(result[k] == v for k, v in capture.inputs(args, delay, role).items())
        archive, owner = source(args, delay, role)
        assert digest(archive) == result["archive"]["sha256"] and owner == result["archive_role"]
        card, replay = result["recorded"], result["replay"]
        assert card["seed"] == result["seed"] and card["notebook"] == replay["notebook"] == args.pins[role]
        assert card["steps"] == replay["matching"] == len(capture.ticks(delay))
        assert card["receipts"] == card["steps"] - 1 and card["ordered_requests"] == replay["ordered_requests"]
        if archived(delay, role):
            prior = args.history[delay]
            old = capture.read(archive.with_name("candidate.json"), prior["report"])
            assert result["prior_report"] == prior["report"] and result["archive"] == old["archive"]
            assert card == old["recorded"] and replay == old["replay"] and not result["invalid"]
        arms[role] = args.ledger(args.tools.reader, archive, owner, card, delay)
        totals.update({k: card[k] for k in ("steps", "receipts", "pictures")})
        totals["replayed"] += replay["matching"]
        totals["minutes"] += result["seconds"] // 60
        totals["invalid_attempts"] += len(result["invalid"])
        for n, failure in enumerate(result["invalid"], 1):
            assert failure["attempt"] == n and failure["role"] == role
            clock = failure.get("clock", {})
            totals["input_errors"] += int(any(clock.get(k) for k in ("agent_errors", "refused", "dropped")))
        scores = {k: s for k, s in card["scores"].items() if k in ("60", "600")}
        rows[role] = dict(report=digest(report), archive=result["archive"], archive_role=owner,
                          invalid=result["invalid"], steps=card["steps"], receipts=card["receipts"],
                          calls=card["calls"], at_handoff=card["at_handoff"], relay_ms=card["relay_ms"],
                          points={k: s["points"] for k, s in scores.items()},
                          witnesses={k: dict(frame=s["frame"], jpegs=s["jpegs"]) for k, s in scores.items()})
    return dict(delay_ms=delay, seconds=result["seconds"], issued=capture.ISSUED,
                delivery=result["delivery"], seed=result["seed"], live=rows,
                comparison=args.compare(arms["parent"], arms["candidate"]))


def summary(args, capture):
    totals = Counter(input_errors=0)
    pairs = [pair(args, capture, delay, totals) for delay in DELAYS]
    assert totals["replayed"] == totals["steps"] == 9544
    assert totals["receipts"] == 9530 and totals["minutes"] == 32
    normal = pairs[0]["live"]
    assert normal["parent"]["points"] == {"60": 1234, "600": 1775}

    def compare(rows):
        values = {role: [p["live"][role]["points"]["60"] for p in rows] for role in ROLES}
        wins = sum(a > b for a, b in zip(values["candidate"], values["parent"], strict=True))
        return dict(parent=sum(values["parent"]), candidate=sum(values["candidate"]), wins=wins)

    original = compare(pairs[1:len(KNOWN)])
    extra = compare(pairs[len(KNOWN):])
    assert original["parent"] == 1971
    passed = (normal["candidate"]["points"]["600"] >= 1775
              and original["wins"] >= 3 and 5 * original["candidate"] >= 6 * original["parent"]
              and extra["candidate"] >= extra["parent"] and totals["input_errors"] == 0)
    result = dict(game=capture.GAME, registration=capture.REGISTRATION, previous=SUMMARY,
                  players=args.pins, pairs=pairs, totals=dict(totals), known=original, extra=extra,
                  panel_passed=passed, selected=args.pins["candidate" if passed else "parent"])
    path = args.out / "episodes/summary.json"
    if args.mode == "check":
        assert capture.read(path) == result
    else:
        args.save(path, result)
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "pack", "check", "summary"))
    for key in ("benchmarks", "kit", "source", "cache", "book47", "book48", "book49"):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    parser.add_argument("pin49")
    parser.add_argument("out", type=lambda p: Path(p).resolve())
    parser.add_argument("delay", type=int, choices=DELAYS, nargs="?")
    parser.add_argument("role", choices=ROLES, nargs="?")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    if (args.delay is None) != (args.role is None):
        parser.error("Specify both delay and role for a single run")
    if (args.mode in ("record", "pack") and not args.role) or (args.mode == "summary" and args.role):
        parser.error("Record and pack take a single run. Summary takes all runs.")
    capture = setup(args)
    if args.mode == "record":
        if archived(args.delay, args.role):
            parser.error("Use pack to verify the existing recording")
        return capture.capture(args)
    if args.role:
        return verify(args, capture, args.delay, args.role)
    if args.mode == "check":
        for delay in DELAYS:
            for role in ROLES:
                verify(args, capture, delay, role)
    return summary(args, capture)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, allow_nan=False))
