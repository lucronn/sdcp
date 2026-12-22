"""Check the packaged repeat and read the four stock decisions, pictures and pictured scores."""

from courses import HERE, PINS, check, compare_until, read
import sys

BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import compare_circuits, read_circuit


def replay(games):
    folder = games / "repeat-B"
    data = check(
        games, "B", "trial", PINS["trial"], folder=folder, course=PINS["cases"]["B"]
    )
    matches = compare_until(games / "B-trial", folder, 896)
    clean = data["clean"] and data["drawn"] == 900 and data["camera_frames"] == 896
    return dict(
        **matches,
        clean=clean,
        qualifies=clean and matches == {"controls": 224, "frames": 896},
    )


def stock():
    old = BENCH / "cavebots/scouting-order/confirmation/stock"
    records = compare_circuits(
        read_circuit(old, PINS["released"]), read_circuit(HERE / "stock", PINS["trial"])
    )
    raw = read(HERE / "stock/gga_run_details.json")["per_game_results"]
    clocks = {
        g["game_id"]: g["elapsed_s"] == 30
        and g["picture_stats"]["drawn"] == 600
        and not any(
            g["render_stats"][k]
            for k in ("input_timeouts", "hangs", "relaunch_reasons")
        )
        for g in raw
    }
    return dict(
        games=records,
        clocks=clocks,
        qualifies=all(v["qualifies"] for v in records.values())
        and all(clocks.values()),
    )
