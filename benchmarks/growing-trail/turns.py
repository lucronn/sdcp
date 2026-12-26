"""Measure accepted turns against successive head positions in the original game pictures."""

from collections import Counter
import argparse
from hashlib import sha256
import json

from measure_trail import HERE, board, contents

VECTORS = {
    "ArrowRight": (1, 0),
    "ArrowDown": (0, 1),
    "ArrowLeft": (-1, 0),
    "ArrowUp": (0, -1),
}


def direction(first, second):
    delta = tuple((b - a + 12) % 25 - 12 for a, b in zip(first, second))
    return next((name for name, vector in VECTORS.items() if vector == delta), None)


def trace(files):
    packets = json.loads(files["pictures.json"])
    viewport = [packets[0]["info"][k] for k in ("width", "height")]
    ticks = {round(t * 20): key for p in packets for t, key in p["recent"]}
    pixels = {}
    readings = {}
    before = head = heading = None
    for tick, key in sorted(ticks.items()):
        if key not in pixels:
            raw = files["pictures/" + key + ".jpg"]
            assert sha256(raw).hexdigest() == key
            pixels[key] = board(raw, viewport)
        body, _ = pixels[key]
        if tick - 1 not in readings:
            before = head = heading = None
        moved = False
        if before is not None and body != before:
            added = body - before
            new_head = next(iter(added)) if len(added) == 1 else None
            directions = (
                {
                    direction(a, new_head)
                    for a in ([head] if head is not None else before)
                }
                if new_head is not None
                else set()
            )
            directions.discard(None)
            heading = next(iter(directions)) if len(directions) == 1 else None
            head = new_head
            moved = True
        before = body
        readings[tick] = (head, heading, moved, key)
    return readings


def measure(files, *, key_to_arrow=None):
    pictures = trace(files)
    replies = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    accepted = {}
    for row, following in zip(replies, replies[1:]):
        frame, receipt = row["frame"], following["previous"]
        key = row.get("key")
        arrow = key_to_arrow.get(key) if key_to_arrow is not None else key
        if (
            row["tool"] == "press_key"
            and arrow in VECTORS
            and following["frame"] == frame + 4
            and receipt["tool"] == "press_key"
            and receipt.get("ok") is True
            and not any(
                receipt.get(k) for k in ("notice", "dropped", "replaced", "error")
            )
            and frame
            < receipt["run_frame"]
            <= receipt["received_frame"]
            <= following["frame"]
        ):
            accepted[frame] = (arrow, receipt["run_frame"])
    events = []
    for frame, (wanted, run) in accepted.items():
        if events and frame < events[-1]["effect_frame"]:
            continue
        start, facing, _, key = pictures[frame]
        if facing is None or facing == wanted:
            continue
        straight = []
        for tick in range(frame + 1, frame + 17):
            if tick not in pictures:
                break
            head, heading, moved, sha = pictures[tick]
            if moved:
                if heading == facing:
                    straight.append(dict(frame=tick, cell=head))
                elif heading == wanted and tick >= run:
                    events.append(
                        dict(
                            frame=frame,
                            run_frame=run,
                            effect_frame=tick,
                            start=start,
                            wanted=wanted,
                            straight_cells=straight,
                            end=head,
                            before=key,
                            after=sha,
                        )
                    )
                    break
                else:
                    break
            if tick in accepted and accepted[tick][0] != wanted:
                break
    return dict(
        accepted_arrows=len(accepted),
        verified_turns=len(events),
        straight_cells_before_turn=dict(
            sorted(Counter(str(len(e["straight_cells"])) for e in events).items())
        ),
        examples=events[:4],
    )


def check(first=False):
    names = ["trial-a", "trial-b", "trial-steer"]
    if not first:
        names.extend(["early-a", "early-b", "early-steer", "early-fresh"])
    return {
        name: measure(contents(HERE / "games" / (name + ".tar.xz"))) for name in names
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", action="store_true")
    print(json.dumps(check(parser.parse_args().first), indent=2))
