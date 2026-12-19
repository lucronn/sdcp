"""Measure how soon a pictured battery, flower or staircase could first be reached."""

from functools import lru_cache
import gzip
import json
from pathlib import Path
import sys

from routes import accepted

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import board, walking_distances


@lru_cache(maxsize=1024)
def first_reward(layout):
    distances = walking_distances(layout)
    # A flower moving one edge may approach by way of the stairs. Allow that
    # route when computing the optimistic bound, even though the player exits.
    flower = walking_distances(layout.replace(">", "."))["flower"]
    flower_turn = (flower + 2) // 2 if flower is not None else None
    choices = [
        d
        for d in (distances["stairs"], distances["battery"], flower_turn)
        if d is not None
    ]
    return dict(
        battery_steps=distances["battery"],
        stair_steps=distances["stairs"],
        nearest_flower_edges=flower,
        earliest_flower_turn=flower_turn,
        earliest_event=min(choices) if choices else None,
    )


def outcome(rows, start):
    first = rows[start]
    entered = first["hud"]
    prior = first
    for row in rows[start + 1 :]:
        if (
            row["frame"] != prior["frame"] + 4
            or not accepted(row, prior)
            or not row.get("hud")
        ):
            return "incomplete evidence", row["frame"]
        hud = row["hud"]
        if (
            hud["floor"] != entered["floor"]
            or hud["nutrients"] != entered["nutrients"]
            or hud["battery"] > prior["hud"]["battery"]
        ):
            return "resource or floor changed", row["frame"]
        if hud["battery"] == 0:
            return "depleted", row["frame"]
        prior = row
    return "practice ended", rows[-1]["frame"]


def measure(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        game = json.load(stream)
    turns = game["turns"]
    attempts = game["attempts"]
    witnesses = []
    for i, attempt in enumerate(attempts):
        start = attempt["opening"]["frame"]
        stop = (
            attempts[i + 1]["opening"]["frame"]
            if i + 1 < len(attempts)
            else turns[-1]["frame"] + 4
        )
        rows = [r for r in turns if start <= r["frame"] < stop]
        for index, row in enumerate(rows):
            layout = board(row)
            if not layout or row["hud"]["battery"] <= 0:
                continue
            price = first_reward(layout)
            if (
                price["earliest_event"] is not None
                and row["hud"]["battery"] >= price["earliest_event"]
            ):
                continue
            result, end = outcome(rows, index)
            witnesses.append(
                dict(
                    attempt=i + 1,
                    frame=row["frame"],
                    source=row["image_sha256"],
                    hud=row["hud"],
                    **price,
                    outcome=result,
                    through_frame=end,
                    elapsed_game_s=(end - row["frame"]) / 20,
                )
            )
            break
    return dict(attempts=len(attempts), witnesses=witnesses)


if __name__ == "__main__":
    prior = HERE.parent / "maze-next-floor"
    inputs = dict(
        april_selected=prior / "april-control-repeat",
        september_selected=prior / "september-control-repeat",
        july_selected=HERE.parent / "maze-flower-response/july-control",
        april_trial=HERE / "april",
    )
    print(
        json.dumps({key: measure(folder) for key, folder in inputs.items()}, indent=2)
    )
