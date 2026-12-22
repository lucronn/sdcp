"""Measure visible onward landings in the two adjacent river lanes after the first home."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def measure(source, game, after, *, opportunity_after=None):
    sys.path.insert(0, str(source.resolve()))
    from moving_lanes import PaintedCourt, half_image, lanes_before_move, painted_shift

    def image(key):
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return half_image(data)

    packets = json.loads((game / "pictures.json").read_bytes())
    first = packets[0]
    court = PaintedCourt.calibrate(image(first["recent"][0][1]), image(first["image"]))
    counts = Counter()
    last_overlap = None
    opportunity = {}
    samples = []
    for packet in packets:
        seconds = packet["seconds"]
        if seconds < after:
            continue
        counts["delivered"] += 1
        old_time, old_key = packet["recent"][0]
        old, board = court.read(image(old_key)), court.read(image(packet["image"]))
        if old is None or board is None:
            continue
        lanes = lanes_before_move(old, board, seconds - old_time, painted_shift)
        if lanes is None:
            continue
        required = .30 * board.pitch
        water = [lanes[board.divider - i] for i in (2, 3)]
        spans = [[(a, b) for a, b in lane.spans if b - a >= required] for lane in water]
        if not all(spans):
            continue
        counts["both_rows_readable"] += 1
        visible = [(max(a, c), min(b, e)) for a, b in spans[0] for c, e in spans[1]
                   if min(b, e) - max(a, c) >= required]
        samples.append(seconds)
        if visible:
            counts["overlap"] += 1
            last_overlap = {
                "seconds": seconds, "jpeg": packet["image"], "frog_row_from_bottom": len(board.banks)-1-board.row,
                "frog_x_fraction": round(board.x / board.width, 4),
                "overlap_x_fraction": [[round(a/board.width, 4), round(b/board.width, 4)] for a, b in visible],
            }
            if opportunity_after is not None and seconds > opportunity_after:
                opportunity.setdefault("first_visible", last_overlap)
                on_connected_log = any(a <= board.x < b and min(b, e) - max(a, c) >= required
                                       for a, b in spans[0] for c, e in spans[1])
                if board.row == board.divider-2 and on_connected_log:
                    opportunity.setdefault("first_frog_on_connected_log", last_overlap)
    result = {"recording": game.name, "after_first_home_seconds": after, **counts,
            "last_overlap": last_overlap,
            "readable_without_overlap_after_last": (sum(t > last_overlap["seconds"] for t in samples)
                                                    if last_overlap else len(samples))}
    if opportunity_after is not None:
        result["opportunity_after_seconds"] = opportunity_after
        result["next_opportunity"] = opportunity
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "originals", "scorecard"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    pair = json.loads(args.scorecard.read_bytes())
    assert pair["course"] == "july"
    result = {}
    for role in ("earlier", "trial"):
        first = pair[role]["route"]["arrivals"][0]["confirmed_seconds"]
        result[role] = measure(args.source, args.originals / ("onward-" + role + "-july"), first)
    print(json.dumps(result, indent=2))
