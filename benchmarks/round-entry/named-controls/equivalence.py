"""Check written and labelled responses on authenticated organizer histories."""
from argparse import ArgumentParser
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


R46 = "f3adbbfa91a902505b2d66a3630846a2a656e35c928b2cdcefae46396b3910e8"
WORDING = "2d7d0ad350256eaebde6ab2e6fc0afae14735bae88ad3f3471d12770178f74b8"
SUMMARY = "9a2ab8897efc66962b41ce825627dbd7722a722eaf85e095e9c909a26ac7b321"
REPORT = "97d6c582c490384527780114168db70d004424a587827e26e1a906f65e1b19b2"


def prior(args, opening, wording, stream):
    """Keep R46 as the camera owner while running the newly installed notebook."""
    panel = opening["pinned"](args.episodes / "summary.json", SUMMARY)
    reference = opening["pinned"](args.benchmarks / "round-entry/flight-time/words46.json", REPORT)
    assert panel["players"]["r46"] == reference["notebook"] == R46
    trials = []
    for row in panel["ordinary"] + panel["delayed"]:
        game, delay = row["game"], row["delay_ms"]
        folder = args.episodes / game / str(delay)
        report = opening["pinned"](folder / "capture.json", row["capture"])
        card = report["players"]["r46"]
        assert card["notebook"] == R46 and card["steps"] == 299 - delay // 200
        if game == "throwm":
            folder = args.benchmarks / "round-entry/release-aim/episodes" / game / str(delay)
            roles = ["parent", "candidate"]
            archive = report["prior_archive"]
        else:
            assert game == "mortar"
            roles = ["r46"]
            archive = report["archive"]
        with stream(folder / "pictures.tar.xz", archive, roles, card) as turns:
            result = wording["compare"](args, game, delay, turns, opening["step"], card)
        trials.append(result)
        print(game, delay, result["matched"], file=sys.stderr, flush=True)
    assert trials == reference["trials"]
    matched = sum(t["matched"] for t in trials)
    assert len(trials) == 10 and matched == 2970
    return dict(notebook=args.pin, camera_notebook=R46, summary=SUMMARY, reference=REPORT,
                matched=matched, rejected=reference["rejected"], trials=trials, passed=True)


def compare(opening, turns, case, card):
    from agent import Agent
    from gga.protocol import ToolSpec

    written, labelled = Agent(), Agent()
    step, physical = opening["step"], opening["physical"]
    text = case["registry"]["controls"]
    other = case["labelled_controls"]
    assert text != other and text.partition("\n")[0] == other.partition("\n")[0]
    wires = sha256()
    matched = presses = 0
    first = None
    for index, (turn, wire, packet, catalog, _) in enumerate(turns, 1):
        frame = packet["frame"]
        assert frame == index * 4 and packet["info"]["controls"] == text
        assert packet["info"]["description"] == case["registry"]["description"]
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        request = packet, [ToolSpec(**item) for item in catalog]
        actual = step(written, request, text)
        assert actual == [turn["tool"], turn["params"]] and physical(actual) >= 0, frame
        # Only the original written actions can support later pictures after a mismatch.
        if first is not None:
            continue
        alternate = step(labelled, request, other)
        if physical(alternate) != physical(actual):
            first = dict(frame=frame, written=actual, labelled=alternate)
            continue
        matched += 1
        presses += int(actual[0] == "press_key")
    assert index == card["steps"] and wires.hexdigest() == card["ordered_requests"]
    return dict(written=text, labelled=other, ordered_requests=wires.hexdigest(), replayed=index,
                matched=matched, matched_presses=presses, first_difference=first)


def current(args, opening, stream):
    summary = args.episodes / "summary.json"
    panel = opening["read"](summary)
    plan = opening["pinned"](args.episodes.parent / "registration.json", panel["registration"])
    assert plan["freeze"] == panel["freeze"] and panel["players"]["candidate"] == args.pin
    assert len(plan["names"]) == 6 and set(plan["names"]) == set(panel["games"])
    games = {}
    for name in plan["names"]:
        case = plan["games"][name]
        folder = args.episodes / name
        row = panel["games"][name]["live"]["candidate"]
        report = opening["pinned"](folder / "candidate.json", row["report"])
        assert report["registration"] == panel["registration"] and report["game"] == case["game"] == name
        assert report["archive"] == row["archive"] and report["role"] == "candidate"
        card, replay = report["recorded"], report["replay"]
        assert card["notebook"] == replay["notebook"] == report["notebook"] == args.pin
        assert card["ordered_requests"] == replay["ordered_requests"]
        assert row["steps"] == card["steps"] == replay["matching"] == case["seconds"] * 5 - 1
        with stream(folder / "candidate.tar.xz", report["archive"], ["candidate"], card) as turns:
            games[name] = compare(opening, turns, case, card)
        print(name, games[name]["matched"], games[name]["first_difference"], file=sys.stderr, flush=True)
    total = sum(g["replayed"] for g in games.values())
    agreed = sum(g["matched"] for g in games.values())
    assert total == 7194
    return dict(notebook=args.pin, summary=opening["digest"](summary), registration=panel["registration"],
                replayed=total, matched=agreed, games=games, passed=agreed == total)


def audit(args):
    rounds = args.benchmarks / "round-entry"
    script = rounds / "flight-time/wording.py"
    assert sha256(script.read_bytes()).hexdigest() == WORDING
    wording = run_path(str(script))
    opener = rounds / "single-opening/opening.py"
    camera = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    assert sha256(opener.read_bytes()).hexdigest() == wording["OPENING"]
    assert sha256(camera.read_bytes()).hexdigest() == wording["CAMERA"]
    opening = run_path(str(opener))
    turns = run_path(str(camera))["camera_turns"]
    opening["installed"](args)
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    reader = Recordings(args.benchmarks)

    @contextmanager
    def stream(path, archive, roles, card):
        assert opening["digest"](path) == archive["sha256"] and archive["roles"] == len(roles)
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(path, roles, root) == archive["pictures"]
            source = root / roles[-1]
            opening["panel"]["verify_files"](source, card["evidence"])
            yield turns(source, card["steps"], partial(Client.serialize_request, None))

    if args.prior:
        args.prefix = False
        return prior(args, opening, wording, stream)
    return current(args, opening, stream)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("episodes", type=lambda p: Path(p).resolve())
    cli.add_argument("--prior", action="store_true", help="Compare on the archived R46 flight-time cameras")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    result = audit(cli.parse_args())
    print(json.dumps(result, indent=2, allow_nan=False))
    if not result["passed"]:
        sys.exit("Labelled actions diverged. See first_difference in the report.")
