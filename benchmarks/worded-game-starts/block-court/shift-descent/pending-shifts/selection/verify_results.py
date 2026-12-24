"""Independently score original stock receipts, save outputs and live Linux Tetris cameras."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

import polars as pl

from live_linux import BENCH, HERE, ROAD, score

sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import compare_circuits, read_circuit


def read(path):
    return json.loads(path.read_bytes())


def confirm_install(folder, pins):
    stage = read(folder)
    manifest = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")
    assert stage["sdk_commit"] == manifest["commit"]
    assert stage["verified_files"] == len(manifest["files"])
    assert stage["game_assets"] == sum(
        name.startswith("assets/") for name in manifest["files"]
    )
    assert stage["notebook"] == pins["notebook"] and stage["source"] == pins["source"]


def stock(evidence):
    games = []
    for folder, pins in (
        (evidence / "previous", read(ROAD / "release.json")),
        (evidence / "candidate", read(HERE / "release.json")),
    ):
        confirm_install(folder / "stage.json", pins)
        games.append(read_circuit(folder, pins["notebook"]))
    rows = compare_circuits(*games)
    if (evidence / "comparison.json").exists():
        assert rows == read(evidence / "comparison.json")
    return rows


def saves(evidence):
    book = read(HERE / "release.json")["notebook"]
    cells = len(read(HERE.parent / "paired-moves.ipynb")["cells"])
    helpers = read(HERE / "package.json")["native_helpers"]
    rows = read(evidence / "saves.json")
    assert set(rows) == {"flat", "nested"}
    for name, data in rows.items():
        log = read(evidence / name / "entry.json")
        prefix = (
            "/kaggle/input/"
            + ("competitions/" if name == "nested" else "")
            + "generalist-gaming-agent/"
        )
        assert log["notebook_sha256"] == data["notebook"] == book
        assert log["cells"] == data["cells"] == cells
        assert sorted(log["compiled_helpers"]) == helpers
        assert (
            log["sdk_path"]
            == data["sdk"]
            == prefix + "kaggle_evaluation/gga/gga_inference_server.py"
        )
        assert (
            pl.read_parquet(evidence / name / "submission.parquet").to_dicts()
            == data["rows"]
            == [{"game_id": "placeholder", "score": 0.0}]
        )
    return rows


def result(evidence):
    circuits = {host: stock(evidence / (host + "-stock")) for host in ("mac", "ubuntu")}
    saved = saves(evidence / "ubuntu-stock/candidate/saves")
    mac = read(HERE.parent / "results.json")["games"]
    linux = {}
    deltas = []
    for board in ("c", "d"):
        folder = evidence / ("ubuntu-tetris-" + board)
        pair = score(board, folder)
        assert pair == read(folder / "score.json")
        for role, pins in (("release", ROAD), ("revised", HERE)):
            confirm_install(
                folder / (role + "-stage.json"), read(pins / "release.json")
            )
            assert pair[role]["seed"] == mac[board][role]["seed"]
        linux[board] = pair
        deltas.append(pair["revised"]["lines"] - pair["release"]["lines"])
    clean = all(
        g["replies"] == 299 and not g["missing_frames"] and not g["unscored_spawns"]
        for pair in linux.values()
        for g in pair.values()
    )
    compatible = all(
        r["qualifies"] for games in circuits.values() for r in games.values()
    )
    return {
        "stock": circuits,
        "saves": saved,
        "linux_tetris": linux,
        "qualified": compatible and clean and min(deltas) >= 0 and sum(deltas) > 0,
    }


def download(evidence):
    evidence.mkdir(parents=True, exist_ok=False)
    for name, asset in read(HERE / "archives.json")["archives"].items():
        with urlopen(asset["url"], timeout=90) as response:
            data = response.read()
        if len(data) != asset["bytes"] or sha256(data).hexdigest() != asset["sha256"]:
            raise ValueError(f"Unexpected release archive for {name}")
        with ZipFile(BytesIO(data)) as files:
            if any(
                Path(m).is_absolute() or ".." in Path(m).parts for m in files.namelist()
            ):
                raise ValueError(f"Unexpected member path in {name}")
            files.extractall(evidence / name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "evidence",
        type=Path,
        help="Directory holding the four extracted evidence archives",
    )
    cli.add_argument("--check", action="store_true")
    cli.add_argument(
        "--download",
        action="store_true",
        help="Fetch the four published archives into a fresh evidence directory",
    )
    args = cli.parse_args()
    if args.download:
        download(args.evidence)
    report = result(args.evidence)
    if args.check:
        assert report == read(HERE / "results.json")
    else:
        print(json.dumps(report, indent=2))
