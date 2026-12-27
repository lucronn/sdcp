"""Check the candidate notebook's replies against the selected notebook's request digests."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "maze-reserves/harvest-step"


def read(path):
    return json.loads(path.read_bytes())


def copy_digest(receipt=None):
    released = read(HERE / "package.json")["notebook"]
    if receipt is None:
        return released
    details = read(receipt)
    if "upload_sha256" in details:
        assert details["released_sha256"] == released
        return details["upload_sha256"]
    assert details["release_notebook"] == released and details["status"] == "COMPLETE"
    return details["returned_sha256"]


def replay_mixed(book, reader, kit, rings, starters, larger, *, receipt=None):
    sys.path.insert(0, str(SELECTED))
    from other_controls import mixed

    assert sha256(book.read_bytes()).hexdigest() == copy_digest(receipt)
    sys.path[:0] = [str(kit), str(reader)]
    return mixed(book, reader, kit, rings, starters, larger)


def verify(folder, *, receipt=None):
    controls = read(SELECTED / "controls.json")
    assert controls["notebook"] == read(SELECTED / "selection.json")["notebook"]
    candidate = copy_digest(receipt)
    files = {"mixed": "mixed.json", "setup": "instructions.json", "racing": "racing.json"}
    checks = {}
    for field, name in files.items():
        record = read(folder / name)
        assert record.pop("notebook") == candidate
        assert record == controls[field], field
        checks[field] = dict(
            matched=(record["unchanged"] + record["maze"]["requests"]
                     if field == "mixed" else record["matched"]),
            digest=sha256(json.dumps(record, sort_keys=True).encode()).hexdigest(),
        )
    total = sum(item["matched"] for item in checks.values())
    assert total == controls["compared"] == 19904
    return dict(selected=controls["notebook"], trial=candidate, replayed=total, checks=checks)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path)
    cli.add_argument("--receipt", type=Path, help="Upload serialization or verified Kaggle receipt")
    cli.add_argument("--mixed", nargs=6, type=lambda s: Path(s).resolve(),
                     metavar=("BOOK", "READER", "KIT", "RINGS", "STARTERS", "LARGER"),
                     help="Replay the mixed cameras alongside an existing racing and setup replay")
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = cli.parse_args()
    if args.mixed:
        data = replay_mixed(*args.mixed, receipt=args.receipt)
        (args.results / "mixed.json").write_text(json.dumps(data, indent=2) + "\n")
    report = verify(args.results, receipt=args.receipt)
    if args.check:
        expected = read(HERE / "regression.json")
        assert expected["trial"] == copy_digest()
        assert report == dict(expected, trial=copy_digest(args.receipt))
        print(report["replayed"], "matching commands")
    else:
        print(json.dumps(report, indent=2))
