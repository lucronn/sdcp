"""Check the earlier wording challenge with the new player's recorded Snake opening."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


def prefix(folder, name):
    with (folder / name).open("rb") as source:
        rows = list(islice(source, 40))
    assert len(rows) == 40
    assert [json.loads(line)["frame"] for line in rows] == list(range(4, 161, 4))
    return rows


def opening(folder, archive, recorded):
    """Use the first forty actual requests, including the responses after the turn."""
    old = [json.loads(s) for s in prefix(archive, "turns.jsonl")]
    new = [json.loads(s) for s in prefix(recorded, "turns.jsonl")]
    def key(row):
        return row["tool"], row["params"]
    assert all(key(a) == key(b) for a, b in zip(old[:24], new[:24], strict=True))
    assert key(old[24]) == ("skip", {}) and key(new[24]) == ("press_key", {"key": "ArrowUp"})
    original = json.loads((archive / "pictures.json").read_bytes())
    actual = json.loads((recorded / "pictures.json").read_bytes())[:40]
    assert len(actual) == len(original) == 40
    assert [r["recent"] for r in original[:26]] == [r["recent"] for r in actual[:26]]
    assert original[26]["image"] != actual[26]["image"]
    folder.mkdir()
    for name in ("turns.jsonl", "camera-requests.jsonl"):
        (folder / name).write_bytes(b"".join(prefix(recorded, name)))
    (folder / "pictures.json").write_text(json.dumps(actual))
    (folder / "pictures").symlink_to(recorded / "pictures", target_is_directory=True)
    return dict(first_new_action=100, old=key(old[24]), new=key(new[24]),
                first_different_decision_picture=108, matching_decisions=24,
                matching_camera_frames_through=104)


def check(args, folder):
    benchmark = args.benchmarks / "rewritten-objectives"
    script = benchmark / "transfer.py"
    assert sha256(script.read_bytes()).hexdigest() == "339e7b34513b03be06c64b08826f327d9ea79835f35019b79e261fdc9cf54134"
    audit = run_path(str(script))
    with tarfile.open(benchmark / "openings.tar.xz") as archive:
        archive.extractall(folder, filter="data")
    root = folder / "inputs"
    root.mkdir()
    for game in audit["CASES"]:
        original = folder / "openings" / game
        if game == "trail":
            difference = opening(root / game, original, args.recording)
        else:
            (root / game).symlink_to(original, target_is_directory=True)
    stage = folder / "player"
    stage.mkdir()
    with chdir(stage):
        result = audit["replay"](args.benchmarks, root, args.kit, args.book, benchmark / "descriptions.json")
    result["changed_opening"] = difference
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "kit", "book", "recording", "output"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use Python -I -B with assertions enabled")
    with TemporaryDirectory() as folder:
        result = check(args, Path(folder))
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(result["total"], "of 48 wording variants matched")
