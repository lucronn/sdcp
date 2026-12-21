"""Recheck the registered fresh puzzle games and the two films from the retained Linux originals."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def check(folder):
    study = folder.parent
    earlier = study.parent / "portable-digits/browser-regular"
    sys.path[:0] = [str(folder), str(study), str(earlier)]
    from verify_live import check as score_games
    from check_measurements import check as score_timings
    from fresh_film import verify as verify_film
    published = read(folder / "results.json")
    original = folder / "linux-live.tar.gz"
    with original.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == published["sha256"]
    timing = score_timings(study, study / "linux-first.json")
    assert timing["qualified_for_live"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(original) as tar:
            tar.extractall(root, filter="data")
        ids = read(study / "frozen.json")
        games = score_games(root / "live", ids, {3: (914627, 840), 4: (352919, 800)})
        assert games == read(root / "fresh-games.json") == published["fresh"]
        for side in (3, 4):
            histories = []
            for role in ("parent", "candidate"):
                source = root / "live" / f"{role}-{side}" / "turns.jsonl"
                histories.append([json.loads(row) for row in source.read_bytes().splitlines()])
            for prior, revised in zip(*histories, strict=True):
                assert all(prior[key] == revised[key] for key in ("frame", "seconds", "action", "board"))
        suites = read(root / "suites.json")
        assert set(suites) == {r + "-" + p for r in ("parent", "candidate") for p in ("ordinary", "minimal")}
        for name, item in suites.items():
            count = 495 if name.startswith("candidate") else 492
            output = (root / item["log"]).read_text()
            assert item["passed"] == (item["exit_code"] == 0 and f"Ran {count} tests" in output and output.rstrip().endswith("OK"))
        assert published["qualified"] == (games["met_fresh_criteria"] and all(x["passed"] for x in suites.values()))
        assert published["suites"] == suites and published["system"] == read(root / "system.json")
        for side, film in zip((3, 4), published["films"], strict=True):
            actual = verify_film(root / "live", side, folder / f"same-{side}x{side}.mp4")
            assert actual["sha256"] == film["sha256"]
            assert actual["frames"] == film["frames"]
    selection = published["selection"]
    if selection["selected"]:
        assert published["qualified"] and selection["after"] == ids["candidate"]
    return {"qualified": published["qualified"], "selected": selection["selected"],
            "games": games["games"], "films": len(published["films"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(check(parser.parse_args().folder.resolve()), indent=2))
