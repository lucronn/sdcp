"""Find the first two consecutive pictures showing the second turn on each opening split."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

from original import HERE, lines, read, save, timeline


def observe(folder, event):
    import agent
    import hexagon

    _, frames = timeline(folder)
    turns = lines(folder / "turns.jsonl")
    first = event["frame"]
    key = event["key"]
    next_arrow = next(
        (t for t in turns if t["frame"] >= first and t["tool"] == "press_key"), None
    )
    if next_arrow is None or next_arrow["params"].get("key") != key:
        return None
    sent = next_arrow["frame"]
    stop = next(
        (t["frame"] for t in turns if t["frame"] > sent and t["tool"] == "press_key"),
        sent + 20,
    )
    ack = next(t for t in turns if t["frame"] == sent + 4)["previous"]
    assert (
        ack["ok"] and ack["tool"] == "press_key" and sent < ack["run_frame"] <= sent + 4
    )
    shift = 1 if key == "ArrowRight" else -1
    lanes = event["rotated"]
    target = lanes[-shift:] + lanes[:-shift]
    assert lanes != target and event["stacks"] != target
    lane, tone = event["incoming_lane"], event["incoming_color"]
    last = None
    for frame in range(ack["run_frame"], min(stop, sent + 20) + 1):
        picture = frames[frame]
        raw = (folder / "pictures" / (picture + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == picture
        board = hexagon.read_board(
            agent.game_thumbnail(raw, 256), agent.component_boxes
        )
        if (
            board is None
            or board[0] != target
            or len(board[1]) != 1
            or board[1][0][1:] != (lane, tone)
        ):
            last = None
            continue
        gap = board[1][0][0]
        if last is not None and last[0] == frame - 1 and last[1] >= gap:
            return dict(
                sent_frame=sent,
                ran_frame=ack["run_frame"],
                first_stable_frame=frame,
                stable_s=frame / 20,
                pictures=[frames[frame - 1], picture],
                gaps=[last[1], gap],
            )
        last = frame, gap
    return dict(sent_frame=sent, ran_frame=ack["run_frame"], first_stable_frame=None)


def measure(root, participant, kit):
    sys.path[:0] = [str(participant), str(kit)]
    report = read(HERE / "results.json")
    out = {}
    for name, row in report["boards"].items():
        event = row["players"]["trial"]["early_turns"][0]
        assert (
            row["first_change"]["same_picture"]
            and event["frame"] == row["first_change"]["frame"]
        )
        witness = {
            r: observe(root / name / "evidence/first" / r, event)
            for r in ("release", "trial")
        }
        ticks = [v and v.get("first_stable_frame") for v in witness.values()]
        out[name] = dict(
            **witness, lead_s=(ticks[0] - ticks[1]) / 20 if all(ticks) else None
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("recordings", "participant", "kit"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = measure(args.recordings, args.participant, args.kit)
    if args.check:
        assert result == read(HERE / "landings.json")
    else:
        save(HERE / "landings.json", result)
    print({name: r["lead_s"] for name, r in result.items()})
