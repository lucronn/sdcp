"""Check the terrain under each pictured flower landing and each earlier forecast."""

from collections import Counter
import gzip
import json
from pathlib import Path

from survey import ARROWS, distance, response

HERE = Path(__file__).resolve().parent


def check():
    forecasts = json.loads((HERE / "local-forecasts.json").read_bytes())
    result = {}
    for day, report in forecasts.items():
        path = (
            HERE.parent / "maze-next-floor" / (day + "-control-repeat") / "run.json.gz"
        )
        with gzip.open(path) as source:
            rows = {r["frame"]: r for r in json.load(source)["turns"]}
        nearby = Counter()
        destinations = Counter()
        sources = {}
        for frame in rows:
            case = response(rows, frame)
            if case is None:
                continue
            (_, _, _, board), _, flower, landed = case
            destinations[board[landed]] += 1
            sources[frame] = board[landed]
            neighbors = {flower + step for step in ARROWS.values()}
            tiles = {
                board[i]
                for i in neighbors
                if 0 <= i < len(board) and distance(i, flower) == 1
            }
            for tile in tiles:
                nearby[tile] += 1
        matched = missed = 0
        excluded = []
        for case in report["cases"]:
            frame = case["frame"]
            tile = rows[frame]["maze_tiles"][case["predicted"]]
            prior = [sources[i] for i in case["witnesses"]]
            correct = case["predicted"] == case["observed"]
            if all(was == tile for was in prior):
                matched += correct
                missed += not correct
            else:
                excluded.append(
                    dict(
                        frame=frame,
                        prior_tiles=prior,
                        predicted_tile=tile,
                        correct=correct,
                    )
                )
        assert matched + missed + len(excluded) == len(report["cases"])
        result[day] = dict(
            eligible_moves=len(sources),
            destinations_before_flower_arrived=dict(destinations),
            had_stairs_beside_flower=nearby[">"],
            matched_terrain_correct=matched,
            matched_terrain_wrong=missed,
            different_destination_terrain=excluded,
        )
    return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
