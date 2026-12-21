"""Cross-check both gateway records, the archived paired games and the measured CPU threshold."""

import gzip
import json
import tarfile
from hashlib import sha256
from pathlib import Path
from statistics import median

import polars as pl
from PIL import Image

from benchmark import IDS
from score import reading, templates

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def earlier_games():
    with tarfile.open(HERE / "earlier-games.tar.xz") as source:
        rows = json.load(source.extractfile("pictured.json"))
        assert len(rows) == 8 and len({(r["host"], r["seed"]) for r in rows}) == 4
        for row in rows:
            suffix = {1904815529: "a", 1534061337: "a", 128318849: "b", 398270449: "b"}[
                row["seed"]
            ]
            path = f"{row['host']}-{row['arm']}-{suffix}"
            result = json.load(source.extractfile(path + "/result.json"))
            assert result["seed"] == row["seed"] and result["moves"] == row["moves"]
            turns = [
                json.loads(line) for line in source.extractfile(path + "/turns.jsonl")
            ]
            assert sum(t["key"] is not None for t in turns) == row["moves"]
            assert not result["errors"] and row["screen_text"] == (
                "You win!" if row["won"] else "Game over!"
            )
            assert source.getmember(path + "/result.jpg").size > 4000
        assert [
            sum(r["won"] for r in rows if r["arm"] == role) for role in ("old", "new")
        ] == [1, 4]
        assert (
            json.load(source.extractfile("animated/result.json"))["verified_moves"]
            == 60
        )


def main():
    earlier_games()
    restored = read("recovery/confirmed-grids.json")
    with gzip.open(HERE / "recovery/boards.jsonl.gz", "rb") as journal:
        turns = {r["frame"]: r for r in map(json.loads, journal)}
    assert restored["matched_live_turns"] == len(turns)
    assert len(restored["events"]) == restored["restored_grids"]
    for event in restored["events"]:
        row = turns[event["frame"]]
        assert (row["image_sha256"], row["tool"], row["params"]) == (
            event["image"],
            event["tool"],
            event["params"],
        )
    models = templates()
    with gzip.open(HERE / "boards.jsonl.gz", "rb") as journal:
        image_ids = {r["frame"]: r["image_sha256"] for r in map(json.loads, journal)}
    assert all(
        image_ids[int(f)] == key for f, key in read("score-strips/sources.json").items()
    )
    for sample in read("score-strips/held-out.json"):
        assert image_ids[sample["frame"]] == sample["image_sha256"]
        with Image.open(
            HERE / "score-strips" / f"check-{sample['frame']}.png"
        ) as strip:
            assert reading(strip, models) == sample["expected"] == sample["reading"]
    for folder in (HERE, HERE / "recovery"):
        finish = json.loads((folder / "finish.json").read_bytes())
        with Image.open(folder / "finish.jpg") as im:
            assert reading(im.crop((0, 86, 840, 145)), models) == finish["score"]
        original = json.loads((folder / "gga_run_details.json").read_bytes())[
            "per_game_results"
        ][0]
        receipt = json.loads((folder / "gateway.json").read_bytes())
        assert (
            original["steps"] == receipt["steps"]
            and original["seed"] == receipt["seed"]
        )
        assert (
            original["cadence_stats"] == receipt["cadence"]
            and original["elapsed_s"] == receipt["seconds"]
        )
        assert original["score"] == receipt["raw_score"] is None
        assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
            receipt["parquet"]
        ]
    fixture, receipt, moves = (
        read(f) for f in ("fixture.json", "gateway.json", "moves.json")
    )
    assert receipt["notebook"] == fixture["notebook"] == IDS["installed"]
    assert receipt["steps"] == moves["decisions"]
    assert receipt["action_errors"] == moves["agent_errors"]
    assert sum(moves["move_outcomes"].values()) == moves["arrows"]
    assert moves["decisions"] == moves["arrows"] + moves["waits"]
    assert (
        moves["last_picture"] == sha256((HERE / "finish.jpg").read_bytes()).hexdigest()
    )
    timings = read("mac-cpu.json")
    assert timings["notebooks"] == IDS and list(timings["all_turns"]) == list(IDS)
    for arm in timings["all_turns"].values():
        assert arm["frames"] == moves["decisions"]
    assert len({arm["actions_sha256"] for arm in timings["all_turns"].values()}) == 1
    pairs = timings["pairs"]
    assert len(pairs) == 8 and timings["frames_per_pair"] == 300
    assert all(
        list(pair) == (list(IDS) if i % 2 == 0 else list(reversed(IDS)))
        for i, pair in enumerate(pairs)
    )
    saving = median(1 - pair["trial"] / pair["installed"] for pair in pairs)
    assert round(100 * saving, 2) == timings["median_paired_cpu_saving_percent"]
    assert (saving >= 0.05) == timings["qualifies_for_live_comparison"]
    return {
        "turns": moves["decisions"],
        "arrows": moves["arrows"],
        "verified": moves["move_outcomes"].get("verified", 0),
        "median_paired_cpu_saving_percent": round(100 * saving, 2),
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
