"""Replay one July notebook and measure which forward river hops passed its checks."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "multiple-frogs"))
from replay import replay


def measure(source, kit, game, arrival):
    sys.path[:0] = [str(source.resolve()), str(kit.resolve())]
    import moving_lanes as player

    choose = player.next_hop
    decide = player.LaneCrossing.decide
    counts = Counter()
    best_margin = None
    times = []
    seconds = None

    def timestamp(reader, observation):
        nonlocal seconds
        seconds = observation.elapsed_s
        return decide(reader, observation)

    def inspect(board, lanes, step, delay, uncertainty=0., **options):
        nonlocal best_margin
        choice = choose(board, lanes, step, delay, uncertainty, **options)
        if seconds < arrival or board.row != board.divider - 2:
            return choice
        current, following = lanes[board.row], lanes[board.row - 1]
        x = board.x + current.speed * delay
        end_x = x + following.speed * (step - delay)
        margin = following.clearance(x, delay, delay)
        minimum = board.pitch * .15
        inside = min(x, end_x, board.width - x, board.width - end_x) >= board.pitch * .48
        times.append(seconds)
        counts["forward_passed"] += int(margin >= minimum and inside)
        counts["both_moving_right"] += int(current.speed > 0 and following.speed > 0)
        best_margin = margin if best_margin is None else max(best_margin, margin)

        # Compare the two strips in this same photograph, before projecting any hop.
        occupied = [(a, b) for a, b in current.spans if a <= board.x < b]
        if len(occupied) == 1:
            left, right = occupied[0]
            counts["frog_on_visible_span"] += 1
            overlap = max((min(right, b) - max(left, a) for a, b in following.spans), default=0)
            counts["occupied_span_overlaps_next_by_two_margins"] += int(overlap >= 2 * minimum)
        return choice

    with patch.object(player.LaneCrossing, "decide", timestamp), patch.object(player, "next_hop", inspect):
        same = replay(source, kit, game)
    if same["matching"] != same["turns"] or not times:
        raise ValueError("The supplied source must reproduce every control and reach the pictured lane")
    return {
        "replay": same, "after_first_home_seconds": arrival, "planner_turns": len(times),
        "first_and_last_seconds": [times[0], times[-1]], **counts,
        "largest_forward_margin_in_reader_pixels": round(best_margin, 2),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "game"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    role = {"baseline-aim-july": "earlier", "aim-1-july": "revised"}[args.game.name]
    card = json.loads((HERE / "july.json").read_bytes())["july"][role]["route"]
    first = card["arrivals"][0]["finish_frame"] / 20
    print(json.dumps(measure(args.source, args.kit, args.game, first), indent=2))
