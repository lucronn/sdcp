"""Trace the first November candidate life from its best picture to its empty battery."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "maze-exits"))
from maze_pixels import (
    counters,
    read_picture,
    stationary_exit_charge,
    walking_distances,
)


def inspect(archive):
    with tarfile.open(archive) as tape:
        practice = json.load(tape.extractfile("practice.json"))
        assert practice["practice_date"] == "2026-11-11"
        assert (
            practice["notebook_sha256"]
            == json.loads((HERE.parent / "identity.json").read_bytes())["candidate"]
        )
        life = practice["maze_attempts"][0]
        assert life["ordinal"] == 1 and life["status"] == "depleted"
        peak, end = life["peak"], life["depletion"]
        rows = {
            r["frame"]: r
            for r in map(json.loads, tape.extractfile("turns.jsonl"))
            if peak["frame"] <= r["frame"] <= end["frame"]
        }
        for point in (peak, end):
            jpeg = tape.extractfile(point["image"]).read()
            turn = rows[point["frame"]]
            assert sha256(jpeg).hexdigest() == point["sha256"] == turn["image_sha256"]
            with Image.open(BytesIO(jpeg)) as image:
                assert counters(image.convert("RGB")) == turn["hud"]
            assert turn["hud"] == {
                k: point[k] for k in ("battery", "nutrients", "floor", "score")
            }
        peak_jpeg = tape.extractfile(peak["image"]).read()
    board, hud = read_picture(BytesIO(peak_jpeg))
    assert (
        board == rows[peak["frame"]]["maze_tiles"] and hud == rows[peak["frame"]]["hud"]
    )
    player = board.index("@")
    distances = walking_distances(board)
    steps = distances["battery"]
    assert steps and player % 30 >= steps
    straight_path = board[player - steps : player + 1]
    assert straight_path == "b" + "." * (steps - 1) + "@"
    pictured = [r for r in rows.values() if r.get("hud")]
    charge = [r["hud"]["battery"] for r in pictured]
    assert charge == sorted(charge, reverse=True) and charge[-1] == 0
    assert all(
        r["hud"]["floor"] == hud["floor"] and r["hud"]["nutrients"] == hud["nutrients"]
        for r in pictured
    )
    assert list(rows) == list(
        range(peak["frame"], end["frame"] + 1, rows[peak["frame"]]["grid_frames"])
    )
    for a, b in zip(list(rows.values()), list(rows.values())[1:]):
        ack = b["previous"]
        assert (
            ack["tool"] == a["tool"]
            and ack["ok"]
            and not any(ack.get(k) for k in ("error", "dropped", "replaced"))
        )
    return dict(
        peak_frame=peak["frame"],
        peak_jpeg=peak["sha256"],
        floor=hud["floor"],
        starting_charge=charge[0],
        distances=distances,
        pictured_battery_direction="left",
        exit_reachable_on_pictured_stationary_pickups=stationary_exit_charge(
            board, charge[0]
        )
        >= 0,
        first_reply=rows[peak["frame"]]["key"],
        end_frame=end["frame"],
        depletion_jpeg=end["sha256"],
        ending_charge=charge[-1],
        elapsed_game_seconds=round(end["seconds"] - peak["seconds"], 1),
        delivered_observations=len(rows),
        arrows=[
            r["key"] for r in rows.values() if (r.get("key") or "").startswith("Arrow")
        ],
    )


if __name__ == "__main__":
    print(json.dumps(inspect(HERE / "mac/november-trial.tar.xz"), indent=2))
