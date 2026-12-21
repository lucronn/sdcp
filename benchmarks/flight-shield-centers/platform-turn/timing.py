"""Measure center extraction on the same precomputed, non-menu ship-density maps."""

import argparse
import json
import platform
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import thread_time_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import playback
from localization import STUDY, centers, density_map


def original(density):
    peak = density.getextrema()[1]
    if peak < 23:
        return None
    y, x = divmod(density.tobytes().index(peak), density.width)
    return x, y


def batch(function, maps):
    start = thread_time_ns()
    for density in maps:
        function(density)
    return (thread_time_ns() - start) / len(maps) / 1_000


def run(case, pictures, rounds):
    frozen = json.loads((STUDY / "freeze.json").read_bytes())
    books = {
        "parent": STUDY.parent / "flood-input-recovery/startup/candidate.ipynb",
        "candidate": STUDY / "candidate.ipynb",
    }
    receipt = json.loads((case / "practice.json").read_bytes())
    assert (
        receipt["notebook_sha256"] == frozen["parent"]
        and receipt["practice_seed_salt"] == "shield-centers-holdout-b"
    )
    rows = list(map(json.loads, (case / "turns.jsonl").read_text().splitlines()))
    maps = []
    with playback.players(books, frozen) as modules:
        parent = modules["parent"]
        for row in rows:
            data = (pictures / (row["image_sha256"] + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == row["image_sha256"]
            board, _ = parent.game_frame(data)
            density, white = density_map(parent, board)
            if parent.play_button(white) is None:
                assert (
                    original(density)
                    == centers(density)[0]
                    == parent.player_ship(*board.split(), white)
                )
                maps.append(density)
    functions = {"installed": original, "trial": centers}
    for fn in functions.values():
        batch(fn, maps)
    samples = []
    for i in range(rounds):
        order = ("installed", "trial") if i % 2 == 0 else ("trial", "installed")
        samples.append({name: batch(functions[name], maps) for name in order})
    return {
        "platform": platform.system(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "clock": "thread_time_ns",
        "scope": "coordinate extraction from an existing density image",
        "seed": receipt["seed"],
        "maps": len(maps),
        "rounds": rounds,
        "median_us": {name: median(r[name] for r in samples) for name in functions},
        "paired_extra_us": median(r["trial"] - r["installed"] for r in samples),
        "per_round_us": samples,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("pictures", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.case, args.pictures, 20), indent=2))
