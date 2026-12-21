"""Reconcile visible walks, pushes and the first winning picture on each paired board."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import read, validate


def fixture():
    new = read(HERE / "fixture-2.json")
    previous = read(HERE.parent / "goal-check/fixture-1.json")
    files = new["games"]["original"]["files"]
    old = previous["games"]["original"]["files"]
    assert {k: v for k, v in new.items() if k != "games"} == {
        k: v for k, v in previous.items() if k != "games"
    }
    assert set(files) == set(old) and {k for k in old if files[k] != old[k]} == {
        "constants.js"
    }
    with (
        TemporaryDirectory() as tmp,
        tarfile.open(HERE / "board-2-source.tar.gz") as arc,
    ):
        assert sorted(arc.getnames()) == sorted(files)
        arc.extractall(tmp, filter="data")
        for name, digest in files.items():
            assert sha256((Path(tmp) / name).read_bytes()).hexdigest() == digest
        (Path(tmp) / "package.json").write_text('{"type":"module"}\n')
        subprocess.run(
            ["node", str(HERE.parent / "goal-check/check_fixture.mjs"), tmp],
            check=True,
            stdout=sys.stderr,
        )


def score(directory, identity):
    raw = validate(directory, identity)
    assert raw["viewport"] == [1050, 880] and len(raw["levels"]) == 1
    assert raw["replies"] == 299 and raw["frames"] == 1196
    assert not raw["transitions"]
    receipt = read(directory / "gateway.json")
    assert (
        receipt["date"] == "2026-12-21"
        and receipt["seconds"] == 60
        and receipt["wall_capped_s"] is None
    )
    assert receipt["action_errors"] == 0 and all(
        receipt["cadence"][k] == 0
        for k in ("replaced", "refused", "dropped", "relaunches", "reloads")
    )
    outcomes = raw["controls_with_following_picture"]
    counts = outcomes["visual_changes"]
    matched = (
        outcomes["matched"]
        == outcomes["uniquely_attributed"]
        == outcomes["inputs_with_next_receipt"]
    )
    win = raw["win"]
    return dict(
        seed=raw["seed"],
        first=raw["levels"][0]["first"],
        goals=raw["levels"][0]["crates"],
        walks=counts.get("walk", 0),
        pushes=counts.get("single_push", 0) + counts.get("final_push", 0),
        win_s=win["seconds"] if win else None,
        win_frame=win["frame"] if win else None,
        all_arrows_matched=matched,
        replies=raw["replies"],
        pictures=raw["frames"],
    )


def results():
    fixture()
    ids = read(HERE / "identity.json")
    boards = {}
    for index in (1, 2):
        baseline = (
            HERE.parent / "goal-check/board-1-trial"
            if index == 1
            else HERE / "board-2-installed"
        )
        left = score(baseline, ids["installed"])
        right = score(HERE / f"board-{index}-trial", ids["trial"])
        assert (
            left["first"] == right["first"]
            and left["seed"] == right["seed"]
            and left["goals"] == right["goals"]
        )
        both_won = left["win_s"] is not None and right["win_s"] is not None
        boards[str(index)] = dict(
            installed=left,
            trial=right,
            walks_saved=left["walks"] - right["walks"],
            seconds_saved=round(left["win_s"] - right["win_s"], 2)
            if both_won
            else None,
            matched=both_won
            and left["all_arrows_matched"]
            and right["all_arrows_matched"]
            and left["pushes"] == right["pushes"]
            and right["win_s"] <= left["win_s"],
        )
    qualifies = (
        all(b["matched"] for b in boards.values())
        and sum(b["walks_saved"] for b in boards.values()) >= 4
        and sum(b["seconds_saved"] for b in boards.values()) >= 0.8
    )
    return dict(boards=boards, qualifies_for_roster=qualifies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = results()
    if parser.parse_args().check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
