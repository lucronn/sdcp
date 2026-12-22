"""Rebuild the notebook pair and reconcile all four public circuits with their original receipts."""

from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

from circuit_film import verify_film
from measure_circuits import (
    GAMES,
    HERE,
    PINS,
    SLOTS,
    game_deadlines,
    lines,
    measured,
    read,
)
from run_circuits import digest
from diagnose_clock import CLOCK, diagnose
from verify_tables import verify as verify_flights

archives = import_module("maze-control-clock.verify")
TAG = "table-reader-circuits"


def passed_suite(path):
    transcript = path.read_text()
    return (
        "Ran 549 tests in " in transcript
        and "skipped" not in transcript
        and transcript.rstrip().endswith("OK")
    )


def verify_openings(root):
    count = 0
    for slot, _, clocked in SLOTS:
        if clocked:
            continue
        for game in GAMES:
            where = root / slot / game
            expected = {
                f"{row['frame']:05d}.jpg": row["image_sha256"]
                for row in lines(where / "turns.jsonl.gz")
                if row["frame"] <= 240
            }
            actual = {p.name: digest(p) for p in (where / "opening").glob("*.jpg")}
            assert actual == expected and actual
            count += len(actual)
    return count


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    verify_flights(cache / "parent-study")
    flights = read(HERE.parent / "results.json")
    assert all(course["eligible"] for course in flights["courses"].values())
    assert flights["prose_repeat"]["eligible"] and not flights["stock_eligible"]
    assert diagnose() == read(CLOCK / "results.json")
    index = read(HERE / "archive.json")
    original = archives.fetch(cache, TAG, index["name"], index["sha256"])
    assert original.stat().st_size == index["bytes"]
    with TemporaryDirectory(dir=cache) as temp:
        root = Path(temp)
        archives.unpack(original, root)
        assert passed_suite(root / "packaged-tests.txt")
        outcome = measured(root)
        assert outcome == read(HERE / "results.json")
        for slot, _, mapped in SLOTS:
            episodes = read(root / slot / "practice.json")["episodes"]
            for episode in episodes:
                game = episode["game"]
                explanation = game_deadlines(root / slot / game)
                grid = episode["decision_grid"]
                assert explanation["mapped"] == mapped
                assert explanation["observed"] == grid["observed_points"]
                assert (
                    explanation["missing_between_observations"]
                    == grid["unobserved_points"]
                )
                assert explanation["missed_points"] == grid["missed_points"]
                registered = outcome["runs"][slot]["games"][game]["timing"]["gaps"]
                assert explanation["gaps"] == [
                    g["budget"] for g in registered if g["budget"] is not None
                ]
        photos = verify_openings(root)
        verify_film(root, read(HERE / "film.json"))
    linux_manifest = HERE / "linux-archive.json"
    if linux_manifest.exists():
        from linux_pair import score

        hosted = read(linux_manifest)
        proof = archives.fetch(cache, hosted.get("tag", TAG), hosted["name"], hosted["sha256"])
        assert proof.stat().st_size == hosted["bytes"]
        with TemporaryDirectory(dir=cache) as temp:
            root = Path(temp)
            archives.unpack(proof, root)
            result = score(root)
            identity = read(root / "kit.json")
            assert identity["github_run"] == hosted["github_run"]
            assert identity["github_revision"] == hosted["github_revision"]
            assert (
                result
                == read(root / "results.json")
                == read(HERE / "linux-results.json")
            )
            for role, games in result["games"].items():
                print(
                    "Linux",
                    role,
                    sum(v["timing"]["observed"] for v in games.values()),
                    "of 596 replies",
                )
    choice = read(HERE / "selection.json")
    promoted = outcome["eligible"]
    assert choice["promoted"] == promoted
    assert (
        choice["previous"] == PINS["released"] and choice["candidate"] == PINS["trial"]
    )
    assert choice["selected"] == PINS["trial" if promoted else "released"]
    if promoted:
        assert passed_suite(HERE / "installed-tests.txt")
        for name, old, expected in (
            ("sdcp-contest.ipynb", "flight-table-trial.ipynb", PINS["trial"]),
            (
                "practice-source.tar.gz",
                "flight-table-source.tar.gz",
                PINS["trial_source"],
            ),
        ):
            canonical = archives.fetch(cache, TAG, name, expected)
            assert canonical.read_bytes() == (cache / "parent-study" / old).read_bytes()
    for slot, result in outcome["runs"].items():
        print(
            slot,
            result["delivered"],
            "of 596 replies,",
            result["matched_pictures"],
            "matching pictures",
        )
    print(photos, "opening pictures checked. Selected notebook", choice["selected"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=lambda value: Path(value).resolve())
    verify(cli.parse_args().cache)
