"""Score three next-square forecasts on the same eligible, actually executed moves."""

from collections import Counter
import gzip
import json
from pathlib import Path
from survey import distance, flowers, response

HERE = Path(__file__).resolve().parent


def compare():
    reports = json.loads((HERE / "local-forecasts.json").read_bytes())
    dates = {}
    total = Counter()
    for day, report in reports.items():
        folder = HERE.parent / "maze-next-floor" / (day + "-control-repeat")
        with gzip.open(folder / "run.json.gz") as stream:
            rows = {r["frame"]: r for r in json.load(stream)["turns"]}
        correct = Counter()
        for case in report["cases"]:
            frame = case["frame"]
            identity, _, flower, observed = response(rows, frame)
            assert (flower, observed) == (case["flower"], case["observed"])
            _, before, _, board = identity
            (previous,) = [
                tile for tile in flowers(before) if distance(tile, flower) <= 1
            ]

            def legal_or_stay(tile):
                if (
                    0 <= tile < len(board)
                    and distance(flower, tile) <= 1
                    and board[tile] not in "#>"
                ):
                    return tile
                return flower

            straight = legal_or_stay(2 * flower - previous)
            reverse = legal_or_stay(previous)
            correct["continue_heading"] += straight == observed
            correct["reverse_heading"] += reverse == observed
            correct["learned_response"] += case["predicted"] == observed
            correct["comparisons"] += 1
        assert report["exact"] == correct["learned_response"]
        dates[day] = dict(correct)
        total.update(correct)
    return {"by_date": dates, "total": dict(total)}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
