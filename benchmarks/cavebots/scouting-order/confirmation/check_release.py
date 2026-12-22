"""Rebuild the public notebooks and score each archived pair directly from its original pictures."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from referee import CASES, EARLIER_CASES, ROLES, checked_pair, read, verdict
from package_checks import packaged_repeat, stock_report
from full_recordings import recording

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(HERE.parents[2] / "maze-control-clock"))
from verify import digest, fetch, unpack

TAG = "serial-cave-mining"
PRIOR_PACKAGE = "d0c7446a5bdb028582f4ab5c1fcb4e68ef899e9580f01dadf3f9e9080d5701e3"


def asset(cache, tag, name, checksum):
    directory = cache / tag
    directory.mkdir(parents=True, exist_ok=True)
    return fetch(directory, tag, name, checksum)


def rebuild(cache, root, selection):
    previous = asset(cache, "maze-display-evidence", "windowed-practice-source.tar.gz", PRIOR_PACKAGE)
    candidate = asset(cache, TAG, selection["source_asset"], selection["source_sha256"])
    released_book = asset(cache, "thrust-flight-evidence", "sdcp-contest.ipynb", selection["previous"])
    trial_book = asset(cache, TAG, selection["notebook_asset"], selection["candidate"])
    base, trial = root / "previous", root / "trial"
    for folder, archive, book in ((base, previous, released_book), (trial, candidate, trial_book)):
        with tarfile.open(archive) as body:
            body.extractall(folder, filter="data")
        rebuilt = root / "rebuilt.ipynb"
        subprocess.run([sys.executable, folder / "build_submission.py", rebuilt], cwd=folder, check=True)
        assert rebuilt.read_bytes() == book.read_bytes()

    # Verify the distribution adds only the tested decision and its focused test.
    with tarfile.open(previous) as a, tarfile.open(candidate) as b:
        old = {m.name for m in a if m.isfile()}
        new = {m.name for m in b if m.isfile()}
        test = "tests/test_cave_scouting_order.py"
        assert new == old | {test} and test not in old
        assert (trial / test).read_bytes() == (STUDY / "test_choice.py").read_bytes()
        for name in old - {"agent.py"}:
            assert (base / name).read_bytes() == (trial / name).read_bytes(), name
    saved_agent = (base / "agent.py").read_bytes()
    subprocess.run(["patch", "-p1", "-i", str(STUDY / "scouting.patch")], cwd=base, check=True)
    assert (base / "agent.py").read_bytes() == (trial / "agent.py").read_bytes()
    (base / "agent.py").write_bytes(saved_agent)
    subprocess.run([sys.executable, STUDY / "test_choice.py"], cwd=trial,
                   env={**os.environ, "PYTHONPATH": str(trial)}, check=True)
    return base


def game(cache, row, tag, folder):
    archive = asset(cache, tag, row["name"], row["sha256"])
    assert archive.stat().st_size == row["bytes"]
    unpack(archive, folder)
    assert len(list((folder / "pictures").glob("*.jpg"))) == row["distinct_jpegs"]


def check_movie(cache, receipt, folder):
    movie = asset(cache, TAG, receipt["name"], receipt["sha256"])
    measured = recording(folder, movie, check_only=True)
    # FFmpeg's color conversion can vary across hosts. The checker enforces the same error limit.
    key = "max_sampled_channel_mean_error"
    assert measured.pop(key) < 8 and receipt[key] < 8
    assert measured == {k: v for k, v in receipt.items() if k != key}


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    selection = read(HERE / "selection.json")
    pins = read(STUDY / "identity.json")
    assert (selection["previous"], selection["candidate"]) == (pins["released"], pins["trial"])
    inventory, films = read(HERE / "archives.json"), read(HERE / "recordings.json")
    earlier = read(STUDY / "archives.json")
    boards, scores, clean = {}, {}, {}
    with TemporaryDirectory(dir=cache) as work:
        source = rebuild(cache, Path(work), selection)
        sys.path.insert(0, str(source))
        for month, day, salt, seconds, order in CASES:
            with TemporaryDirectory(dir=work) as batch:
                folder = Path(batch)
                for role in order:
                    name = f"{month}-{role}"
                    game(cache, inventory[name], TAG, folder / name)
                    check_movie(cache, films[name], folder / name)
                scores[month], boards[month], clean[month] = checked_pair(folder, month + "-", day, salt, seconds)
        with TemporaryDirectory(dir=work) as batch:
            folder = Path(batch)
            for role in ROLES:
                name = "full-nov-" + role
                game(cache, earlier[name], earlier[name]["tag"], folder / name)
            november, boards["nov"], clean["nov"] = checked_pair(folder, "full-nov-", *EARLIER_CASES["nov"], 600)
        report = verdict(scores, boards, clean, november, HERE / "schedule.jsonl")
        assert report == read(HERE / "results.json")
        eligible = report["qualifies_for_packaging"]
        if eligible:
            folder = Path(work)
            game(cache, inventory["package-repeat"], TAG, folder / "repeat")
            game(cache, earlier["aug-trial"], "mine-scouting-evidence", folder / "original")
            replay = packaged_repeat(folder / "original", folder / "repeat")
            circuit = stock_report(HERE / "stock")
            assert replay == read(HERE / "repeat.json") and circuit == read(HERE / "stock.json")
            eligible = replay["qualifies"] and circuit["qualifies"]
        assert selection["promoted"] == eligible
        assert selection["selected"] == pins["trial" if eligible else "released"]
        print(json.dumps(dict(map_conditions=report["conditions"], outcomes=report["outcome_differences"],
                              selected=selection["selected"]), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
