"""Restore the frozen drivers and audit each paired game from the published camera archives."""

import json
import shutil
import subprocess
import sys
import tarfile
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PREVIOUS = HEALTH / "stable-racing-edges"
DRIVER = PREVIOUS / "refills"
sys.path.insert(0, str(PREVIOUS))
from native_results import one, read, summarize
from first_turns import probe_road
from verify_native import audit_pair, verifier
from restore_descent import rebuild


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def prepare_players(package, published_player, kit, scratch, *, driver=DRIVER):
    expected_kit = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"]
    assert all(
        digest(kit / name) == expected for name, expected in expected_kit.items()
    )
    ids = read(driver / "builds.json")
    assert digest(package) == read(driver / "release.json")["source"]
    players = scratch / "players"
    players.mkdir()
    base, trial = players / "release", players / "trial"
    with tarfile.open(package) as archive:
        archive.extractall(base, filter="data")
    shutil.copytree(base, trial)
    subprocess.run(
        ["patch", "-p1", "-i", driver / "planner.patch"], cwd=trial, check=True
    )
    for role, identity in ids.items():
        rebuild(
            players / role,
            players / (role + ".ipynb"),
            identity,
            read(PREVIOUS / "package.json")["native_helpers"],
        )
    assert published_player.read_bytes() == (players / "trial.ipynb").read_bytes()
    return players


def compare_road(root, road, index, labels, player, kit, repeated):
    seed = read(PREVIOUS / "courses.json")["primary"][road]
    row, used = one(
        root, road, seed, index, labels, player, kit, study=DRIVER, repeats=repeated
    )
    if road == "held1":
        earlier = read(PREVIOUS / "split-results.json")["refills"]
        assert earlier["complete"] and row["complete"]
        assert (
            row["attempts"][row["selected"]] == earlier["attempts"][earlier["selected"]]
        )
        assert row["between_drivers"] == earlier["between_drivers"]
    return row, used


def report(rows):
    previous = read(PREVIOUS / "native.json")["roads"]
    for key, row in rows.items():
        old = previous[key]
        assert old["complete"] and old["seed"] == row["seed"]
        combined = old["attempts"][old["selected"]]["trial"]
        row["combined_filter"] = {
            "best": combined["best"],
            "crashes": len(combined["cards"]),
        }
    return summarize(rows)


def verify(assets, earlier_assets, package, kit, scratch, *, write=False):
    manifest = read(HERE / "archives.json")
    first = manifest["groups"]["roads"]
    repeated = manifest["groups"].get("repeat", {})
    schedule = read(PREVIOUS / "courses.json")["primary"]
    assert set(first) == set(schedule) - {"held1"} and set(repeated) <= set(first)
    earlier = read(PREVIOUS / "split-archives.json")
    carry = earlier["groups"]["refills"]["first"]["held1"]
    assert manifest["carried"] == carry
    labels = read(HERE / "score-labels.json")
    rows, used, probes = {}, set(), {}
    with TemporaryDirectory(dir=scratch) as path:
        root = Path(path)
        book = earlier_assets / earlier["notebooks"]["refills"]["asset"]
        players = prepare_players(package, book, kit, root)
        for index, road in enumerate(schedule):
            old = road == "held1"
            groups = {"roads": {road: carry if old else first[road]}}
            if road in repeated:
                groups["repeat"] = {road: repeated[road]}
            with TemporaryDirectory(dir=root) as temp:
                out = Path(temp) / "captures"
                verifier.restore_archives(
                    earlier_assets if old else assets,
                    out,
                    {"package": {}, "groups": groups},
                )
                for group in groups:
                    audit_pair(
                        out / group / road, road, players, kit, DRIVER, health=HEALTH
                    )
                rows[road], keys = compare_road(
                    out, road, index, labels, players / "trial", kit, repeated
                )
                used.update(keys)
                probes[road] = probe_road(out, road, rows[road], players / "trial", kit)
            print("Verified", road, flush=True)
    assert used == set(labels)
    result = report(rows)
    for name, data in (("results.json", result), ("first-turns.json", probes)):
        destination = HERE / name
        if write:
            destination.write_text(json.dumps(data, indent=2) + "\n")
        else:
            assert read(destination) == data
    print(result["totals_on_complete"], flush=True)
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in (
        "assets",
        "earlier_assets",
        "unfiltered_source_package",
        "organizer_kit",
        "scratch",
    ):
        p.add_argument(name, type=Path)
    p.add_argument(
        "--write",
        action="store_true",
        help="write a new measurement instead of checking the published one",
    )
    a = p.parse_args()
    verify(
        a.assets.resolve(),
        a.earlier_assets.resolve(),
        a.unfiltered_source_package.resolve(),
        a.organizer_kit.resolve(),
        a.scratch.resolve(),
        write=a.write,
    )
