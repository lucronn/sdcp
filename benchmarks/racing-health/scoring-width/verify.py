"""Rebuild the frozen notebooks and reconstruct the comparison from the published evidence."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from types import SimpleNamespace

from measure import study
from run import HERE, fetch, read, stage, verified


def replay_generated(role, exact_jpeg):
    sys.path.insert(0, str(HERE.parent / "courses"))
    from fast_courses import FastCourse

    courses = HERE / "courses"
    summaries = read(courses / (role + ".json"))
    assert len(summaries) == 8
    with gzip.open(courses / (role + ".jsonl.gz"), "rt") as journal:
        rows = iter(map(json.loads, journal))
        for index, original in enumerate(summaries):
            seed = 43153 + index * 613
            game = FastCourse(seed, False)
            game.rates = ([6, 9, 12, 15, 18, 21], [12, 15, 18, 21, 24], [6])[index % 3]
            while game.tick < 900 and game.hp > 0:
                course, frame, jpeg, tool, params, *after = next(rows)
                assert (course, frame) == (index, game.tick) and tool in ("skip", "sequence")
                if exact_jpeg:
                    assert sha256(game.observation().image).hexdigest() == jpeg
                game.advance(SimpleNamespace(tool=tool, params=params))
                assert after == [game.tick, game.score, round(game.hp, 5), game.hits, game.potions]
            assert original == dict(seed=seed, ticks=game.tick, score=game.score, health=round(game.hp, 5),
                                    hits=game.hits, pickups=game.potions)
        assert next(rows, None) is None


def verify(work, archive_path, exact_jpeg):
    stage(work)
    ids = read(HERE / "archive.json")
    archive = work / "four-stock-roads.tar.zst"
    data = fetch(ids["url"]) if archive_path is None else archive_path.read_bytes()
    archive.write_bytes(verified(data, ids["sha256"], archive.name))
    stock = work / "races"
    with subprocess.Popen(["zstd", "-dq", "-c", str(archive)], stdout=subprocess.PIPE) as decoder:
        with tarfile.open(fileobj=decoder.stdout, mode="r|") as races:
            races.extractall(stock, filter="data")
        while decoder.stdout.read(65536):
            pass
        assert decoder.wait() == 0
    assert read(stock / "host.json")["github_run"] == ids["github_run"]
    for role in ("installed", "candidate"):
        archived = (stock / (role + "-tests.log")).read_text()
        assert "Ran 545 tests" in archived and archived.rstrip().endswith("OK")
        replay_generated(role, exact_jpeg)
    sys.path.insert(0, str(work / "installed"))
    measured = study(stock, HERE / "courses")
    assert measured == read(HERE / "results.json")
    print(json.dumps(measured, indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", type=lambda p: Path(p).resolve(), help="a new working directory")
    cli.add_argument("--archive", type=Path, help="use a local copy of the original Linux archive")
    cli.add_argument("--exact-jpegs", action="store_true", help="also compare regenerated fixture JPEG bytes")
    args = cli.parse_args()
    verify(args.work, args.archive, args.exact_jpegs)
