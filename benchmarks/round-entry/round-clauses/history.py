"""Check installed player resets on 32 recorded histories and compare replies with revision 50."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


CONTROL = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
REFERENCE = "009dd1740e9bc519a378b97e10bcef6c8bbb2d7bc4d2050637987ba95cef394c"
REGRESSION = "d39a3088a9dd3d83aa4299f051ce59086a281936dc96fe585b7d6f1438922271"


def compare(args):
    rounds = args.benchmarks / "round-entry"
    script = rounds / "monochrome/regression.py"
    assert sha256(script.read_bytes()).hexdigest() == REGRESSION, script
    prior = run_path(str(script))
    baseline = prior["read"](rounds / "monochrome/regression.json", REFERENCE)
    assert baseline["candidate"] == CONTROL
    previous = baseline["history"]["games"]
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == args.pin
    for name in ("returning-title/parity.py", "still-questions/replay.py", "late-skip/repeat.py"):
        assert sha256((rounds / name).read_bytes()).hexdigest() == prior["HELPERS"][name], name
    camera = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    assert sha256(camera.read_bytes()).hexdigest() == prior["CAMERA"], camera
    suite = prior["script"](rounds / "release-aim/parity.py", prior["PARITY"])
    _, replay, _, summary, freeze = suite["camera"](args)
    from agent import Agent
    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    persistent = Agent()
    games = {}
    for name, folder, card, role, _ in replay["sessions"](summary, freeze, "candidate", True):
        assert name == card["game"] and name not in games
        archive = folder / "pictures.tar.xz"
        assert replay["digest"](archive) == card["archive"]["sha256"], name
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, card["order"], root) == card["archive"]["pictures"]
            # The replay checks every action against a fresh agent for this game.
            # Past the first changed action the fixed packets only test state carryover.
            row = replay["compare"](args, persistent, root / role, card["players"][role], False)
        old = previous[name]
        assert row["inputs"] == old["inputs"] and row["requests"] == old["requests"], name
        first = row["first_difference_from_recorded_frame"]
        matched = row["replies"] == old["replies"]
        if matched:
            assert first == old["first_difference_from_recorded_frame"], name
        games[name] = dict(**row, matched_prefix=row["requests"] if first is None else first // 4 - 1,
                           matches_control=matched, control_replies=old["replies"],
                           control_first_difference_from_recorded_frame=old["first_difference_from_recorded_frame"])

    total = sum(row["requests"] for row in games.values())
    assert list(games) == list(previous) and len(games) == 32 and total == 9568
    changed = [name for name, row in games.items() if not row["matches_control"]]
    return dict(control=CONTROL, candidate=args.pin, reference=REFERENCE,
                matches_fresh=total, resets=len(games) - 1, unchanged=len(games) - len(changed),
                changed=changed, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
