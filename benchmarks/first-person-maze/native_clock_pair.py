"""Compare two real organizer clocks, including the first request and its next slot."""
from argparse import ArgumentParser
import json
from pathlib import Path

from compare_openings import compare as compare_openings
from distant_step import compare as compare_journals


def first_reply(game):
    with (game / "turns.jsonl").open() as records:
        first = json.loads(next(records))
        second = json.loads(next(records))
    return {
        "frame": first["frame"], "picture": first["image_sha256"], "move": [first["tool"], first["params"]],
        "relay_ms": first["relay_ms"], "next_frame": second["frame"], "acknowledgment": second["previous"],
    }


def compare(earlier, revised):
    opening = compare_openings(earlier, revised)
    assert opening["same_seed"]
    before, after = first_reply(earlier), first_reply(revised)
    matched = all(before[key] == after[key] for key in ("frame", "picture", "move"))
    return {"opening": opening, "earlier": before, "revised": after, "matched_first_request": matched,
            "first_reply_delta_ms": round(after["relay_ms"] - before["relay_ms"], 3) if matched else None,
            "full_clock": compare_journals(earlier, revised)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier", type=Path)
    cli.add_argument("revised", type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.earlier, args.revised), indent=2))
