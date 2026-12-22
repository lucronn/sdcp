"""Count pictured river decisions after the first landing in the two July runs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def measure(source, game, arrival):
    sys.path.insert(0, str(source.resolve()))
    from moving_lanes import PaintedCourt, half_image

    def image(key):
        jpeg = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        return half_image(jpeg)

    packets = json.loads((game / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
    court = PaintedCourt.calibrate(image(packets[0]["recent"][0][1]), image(packets[0]["image"]))
    counts = Counter()
    final = None
    for packet, turn in zip(packets, turns, strict=True):
        assert packet["frame"] == turn["frame"] and packet["image"] == turn["image_sha256"]
        if packet["frame"] < arrival:
            continue
        board = court.read(image(packet["image"]))
        if board is None:
            continue
        final = {"seconds": packet["seconds"], "row": board.row, "x": round(board.x, 1)}
        if board.row == board.divider - 2:
            counts[turn["key"] or "wait"] += 1
    return {"decisions_on_second_river_lane": sum(counts.values()), "controls": dict(counts), "last": final}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("games", type=Path)
    args = cli.parse_args()
    cards = json.loads(Path(__file__).with_name("july.json").read_bytes())["july"]
    result = {}
    for role, name in (("earlier", "baseline-aim-july"), ("revised", "aim-1-july")):
        spawn = cards[role]["route"]["arrivals"][0]["finish_frame"]
        result[role] = measure(args.source, args.games / name, spawn)
    print(json.dumps(result, indent=2))
