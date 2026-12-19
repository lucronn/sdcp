"""Check two original practices, including every receipt and original image of the July crossing."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-stair-arrivals"))
from check import OFFSETS, read_picture, validate_window
from replay import game


def receipt(folder, identity, day, seconds):
    ids = json.loads((HERE / "identity.json").read_bytes())
    g = game(folder)
    r = g["practice"]
    (official,) = g["official"]
    assert (
        ids[identity] == r["notebook_sha256"] == g["served"]
        and ids[identity + "_agent"] == r["source_sha256"]
    )
    assert (
        official["status"] == "ok" and official["game_id"] == r["game"] == "blarglike"
    )
    assert r["practice_date"] == day and r["seed"] == official["seed"]
    assert (
        r["game_s"] == official["elapsed_s"] == seconds and r["wall_capped_s"] is None
    )
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
        r["gateway_row"]
    ]
    rows = {row["frame"]: row for row in g["turns"]}
    assert len(rows) == len(g["turns"]) == r["steps"] == official["steps"]
    expected = set(range(4, 20 * seconds, 4))
    assert rows.keys() <= expected and r["decision_grid"]["unobserved_points"] == len(
        expected - rows.keys()
    )
    delivery = dict(
        issued=len(rows),
        missing=sorted(expected - rows.keys()),
        action_errors=official["action_errors"],
        notebook_errors=r["agent_errors"],
        refused=r["refused"],
        dropped=r["dropped"],
        raw_score=official["score"],
        gateway_score=r["gateway_row"]["score"],
    )
    return rows, delivery, r["seed"]


def crossings(folder, rows, board, hud, first, second):
    answer = []
    middle = board.index("@") + OFFSETS[first]
    stairs = board.index(">")
    for frame, row in rows.items():
        if (
            row.get("maze_tiles"),
            row.get("hud"),
            row["tool"],
            row["params"].get("key"),
        ) != (board, hud, "press_key", first):
            continue
        trace = []
        for stamp in range(frame, frame + 25, 4):
            probe = rows.get(stamp)
            if probe is None or not probe.get("maze_tiles"):
                break
            trace.append(dict(**probe, raw=probe["maze_tiles"], corrections=[]))
        crossing = (
            validate_window(trace, first, second, middle, stairs) if trace else None
        )
        if crossing is None:
            continue
        pictures = []
        for sample in trace:
            if sample["frame"] > crossing["arrival"]:
                break
            digest = sample["image_sha256"]
            path = folder / "pictures" / (digest + ".jpg")
            if not path.exists():
                break
            assert sha256(path.read_bytes()).hexdigest() == digest
            cells, resources = read_picture(path)
            assert (cells, resources) == (sample["maze_tiles"], sample["hud"])
            pictures.append(dict(frame=sample["frame"], picture=digest))
        if len(pictures) == crossing["duration_frames"] // 4 + 1:
            answer.append(
                dict(
                    **crossing,
                    elapsed_game_s=crossing["duration_frames"] / 20,
                    pictures=pictures,
                )
            )
    return answer


def compare(a, b):
    day = "2026-07-23"
    bases = game(HERE.parent / "maze-flower-response/july-control")
    source = next(r for r in bases["turns"] if r["frame"] == 448)
    first, second = "ArrowDown", "ArrowLeft"
    before, selected, seed_a = receipt(a, "selected", day, 30)
    after, trial, seed_b = receipt(b, "candidate", day, 30)
    assert seed_a == seed_b == bases["practice"]["seed"]
    one = crossings(a, before, source["maze_tiles"], source["hud"], first, second)
    two = crossings(b, after, source["maze_tiles"], source["hud"], first, second)
    result = dict(
        date=day,
        seed=seed_a,
        selected=selected,
        trial=trial,
        selected_crossings=one,
        trial_crossings=two,
    )
    matches = []
    for control in one:
        for candidate in two:
            if control["pictures"][0]["picture"] == candidate["pictures"][0]["picture"]:
                assert all(
                    control[key] == candidate[key]
                    for key in ("floor_to", "food", "charge")
                )
                final_a = before[control["arrival"]]
                final_b = after[candidate["arrival"]]
                same_floor = (final_a["maze_tiles"], final_a["hud"]) == (
                    final_b["maze_tiles"],
                    final_b["hud"],
                )
                matches.append(
                    dict(
                        source_picture=control["pictures"][0]["picture"],
                        same_arrival_board_and_hud=same_floor,
                        same_arrival_jpeg=final_a["image_sha256"]
                        == final_b["image_sha256"],
                        saved_game_s=(
                            control["duration_frames"] - candidate["duration_frames"]
                        )
                        / 20,
                    )
                )
    result["matched"] = matches
    return result


if __name__ == "__main__":
    folders = [Path(p).resolve() for p in sys.argv[1:]] or [
        HERE / "linux-selected",
        HERE / "linux-trial",
    ]
    print(json.dumps(compare(*folders), indent=2))
