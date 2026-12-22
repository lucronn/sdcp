"""Read the continuous routes, occupied bridge bays, and organizer receipts of a 90-second game."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bridge_review import review


def bay_bounds(photo):
    with Image.open(BytesIO(photo)) as image:
        row = np.asarray(image.convert("RGB"), dtype=np.int16)[34, 10:858]
    opening = row[:, 0] - row[:, 1] < 30
    edges = np.flatnonzero(np.diff(np.r_[False, opening, False])).tolist()
    bounds = [(10 + a, 10 + b) for a, b in zip(edges[::2], edges[1::2]) if b - a > 30]
    if len(bounds) != 5:
        raise ValueError("The opening picture does not have five readable bridge bays")
    return bounds


def score(game, expected):
    raw = json.loads((game / "practice.json").read_bytes())
    if raw["notebook_sha256"] != expected:
        raise ValueError("Unexpected notebook")
    (official,) = json.loads((game / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    packets = json.loads((game / "pictures.json").read_bytes())
    turns = [
        json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()
    ]
    assert raw["seed"] == official["seed"] and raw["game_s"] == 90
    assert not set(packets[0]["info"]) & {"title", "game_id", "genre"}
    received = []
    for i, (p, t) in enumerate(zip(packets, turns, strict=True)):
        assert p["frame"] == t["frame"] and p["image"] == t["image_sha256"]
        if i:
            received.append(
                bool(t["previous"].get("ok"))
                and t["previous"].get("tool") == turns[i - 1]["tool"]
            )
    opening = packets[0]["recent"][0][1]
    data = (game / "pictures" / (opening + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == opening
    bays = bay_bounds(data)
    observed = review(game, follow_respawns=True)
    occupants = set()
    arrivals = []
    for arrival in observed["crossings"]:
        route = arrival["trajectory"]
        (bay,) = (i for i, (a, b) in enumerate(bays, 1) if a <= route[-1]["x"] < b)
        if bay in occupants:
            raise ValueError("Landing went to a bay already credited during this round")
        occupants.add(bay)
        arrivals.append(
            {
                "bay": bay,
                "landing_seconds": arrival["landing"],
                "confirmed_seconds": arrival["confirmed"],
                "start_frame": route[0]["frame"],
                "finish_frame": route[-1]["frame"],
                "continuous_frames": len(route),
                "new_frog": arrival["new_frog"],
                "finish_jpeg": route[-1]["jpeg"],
            }
        )
    grid = raw["decision_grid"]
    regular = set(range(4, 1800, 4))
    assert grid["first_frame"] == 4 and len(turns) == len({t["frame"] for t in turns})
    return {
        "notebook": expected,
        "seed": raw["seed"],
        "opening": opening,
        "turns": len(turns),
        "scheduled": len(regular),
        "missing": sorted(regular - {t["frame"] for t in turns}),
        "drawn": official["picture_stats"]["drawn"],
        "acknowledged": sum(received),
        "expected_acknowledgments": len(received),
        "refused": raw["refused"],
        "dropped": raw["dropped"],
        "callback_errors": raw["agent_errors"],
        "action_errors": official["action_errors"],
        "furthest_continuous_row": observed["furthest_continuous_row"],
        "arrivals": arrivals,
        "empty_bays_after_confirmed_arrivals": sorted(set(range(1, 6)) - occupants),
        "next_frogs": observed["respawns"],
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("notebook")
    args = cli.parse_args()
    print(json.dumps(score(args.game, args.notebook), indent=2))
