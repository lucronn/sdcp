"""Check every recorded early choice and rerun the first example on its original pictures."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import classify_move


def validate(modules):
    sys.path.insert(0, str(modules))
    import agent

    for name, original in (
        ("first", HERE.parent / "recovery"),
        ("second", HERE.parent / "second-board/recovery"),
    ):
        shadow = json.loads((HERE / f"shadow-{name}.json").read_bytes())
        records = list(
            map(
                json.loads,
                gzip.decompress(
                    (original / "boards.jsonl.gz").read_bytes()
                ).splitlines(),
            )
        )
        lookup = {r["frame"]: i for i, r in enumerate(records)}
        assert shadow["matched_controls"] == len(records) == 1799 and shadow["shadow"]
        assert len(shadow["events"]) == {"first": 26, "second": 28}[name]
        for e in shadow["events"]:
            interval = records[
                lookup[e["prior_frame"]] : lookup[e["following_frame"]] + 1
            ]
            assert [r["frame"] for r in interval] == list(
                range(e["prior_frame"], e["prior_frame"] + 13, 4)
            )
            start, ack, moving, end = interval
            assert [start["board"], ack["board"], moving["board"]] == [
                e["before"],
                e["before"],
                None,
            ]
            assert (
                start["image_sha256"] == e["previous_picture"]
                and moving["image_sha256"] == e["picture"]
            )
            assert (
                moving["frame"] == e["frame"]
                and end["key"] == e["arrow"] == e["following_arrow"]
            )
            assert (
                start["key"] == e["prior_key"]
                and ack["tool"] == moving["tool"] == "skip"
            )
            assert classify_move(interval)[0] == e["preceding_slide"] == "verified"
            ranks = tuple(v.bit_length() - 1 if v else 0 for v in e["before"])
            direction = agent.ARROWS.index(e["prior_key"])
            answer, possibilities = agent.unanimous_merge_turn(ranks, direction)
            assert (
                agent.ARROWS[answer] == e["arrow"]
                and len(possibilities) == e["possible_boards"]
            )
        if name == "first":
            event = shadow["events"][0]
            player = agent.SlidingPuzzle(agent.ARROWS)
            player.geometry = tuple(event["geometry"])
            for f in range(event["prior_frame"], event["frame"] + 1, 4):
                raw = (HERE / "first-move" / f"{f}.jpg").read_bytes()
                r = records[lookup[f]]
                assert sha256(raw).hexdigest() == r["image_sha256"]
                obs = SimpleNamespace(
                    frame=f, last_action=r["previous"], info={"grid_frames": 4}
                )
                control = player.decide(
                    agent.game_thumbnail(raw, 512), r["seconds"], obs
                )
                assert control == (
                    ("press_key", {"key": event["arrow"]})
                    if f == event["frame"]
                    else (r["tool"], r["params"])
                )
            assert player.settling is not None
            following = event["following_frame"]
            raw = (HERE / "first-move" / f"{following}.jpg").read_bytes()
            assert sha256(raw).hexdigest() == records[lookup[following]]["image_sha256"]
    print(
        "Verified both 1,799-turn journals, all 54 choices and the first early arrow on its original pictures."
    )


if __name__ == "__main__":
    validate(Path(sys.argv[1]).resolve())
