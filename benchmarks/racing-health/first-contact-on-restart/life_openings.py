"""Locate the first observed difference between the openings on the first and fifth lives."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path

from PIL import ImageChops

from clearance import decision
from measure import HERE, parsed, picture, read, timeline


def compare(r1, r5, agent):
    races = [r / "pair14-player" for r in (r1, r5)]
    images = [timeline(parsed(r, "packets.jsonl")) for r in races]
    turns = [
        {t["frame"]: [t["tool"], t["params"]] for t in parsed(r, "turns.jsonl")}
        for r in races
    ]
    starts = [read(HERE / "choices.json")[s]["frame"] for s in ("first", "fifth")]
    ends = [
        next(
            (
                t
                for t in read(folder / "player-audit.json")["crash_frames"]
                if t > start
            ),
            2400,
        )
        for folder, start in zip((r1, r5), starts, strict=True)
    ]
    events = {}
    for elapsed in range(
        min(end - start for start, end in zip(starts, ends, strict=True))
    ):
        ticks = [s + elapsed for s in starts]
        boards = [
            picture(r, im[t], agent)
            for r, im, t in zip(races, images, ticks, strict=True)
        ]
        crops = [b.crop((0, 32, 256, 256)) for b in boards]
        diff = ImageChops.difference(*crops).getbbox()
        if diff and "pixels_below_score" not in events:
            events["pixels_below_score"] = {
                "offset": elapsed,
                "frames": ticks,
                "difference_box": [diff[0], diff[1] + 32, diff[2], diff[3] + 32],
            }
        colors = [agent.race_colors(b) for b in boards]
        marks = [sorted(agent.road_marks(c.hazards)) for c in colors]
        if marks[0] != marks[1] and "orange_marks" not in events:
            events["orange_marks"] = {
                "offset": elapsed,
                "frames": ticks,
                "marks": marks,
            }
        cars = [agent.track_player(c.car, c.filled) for c in colors]
        if cars[0] != cars[1] and "car_or_fill" not in events:
            events["car_or_fill"] = {"offset": elapsed, "frames": ticks, "cars": cars}
        if (
            elapsed % 4 == 0
            and "reply" not in events
            and turns[0][ticks[0]] != turns[1][ticks[1]]
        ):
            events["reply"] = {
                "offset": elapsed,
                "frames": ticks,
                "values": [d[t] for d, t in zip(turns, ticks, strict=True)],
            }
        if len(events) == 4:
            break
    return events


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path)
    parser.add_argument("player", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    sys.path[:0] = [str(a.player.resolve()), str(a.kit.resolve())]
    import agent

    root = a.recordings
    result = read(HERE / "measurements.json")
    assert result["comparable"]

    def source(case):
        group = result["selected"][case].removesuffix("-" + case)
        return root / group / case

    cases = {
        "selected": ("control", "control"),
        "neutral": ("first", "fifth"),
        "left": ("escape-first", "escape-fifth"),
    }
    rows = {
        k: compare(source(first), source(fifth), agent)
        for k, (first, fifth) in cases.items()
    }
    next_replies = {}
    for life in ("first", "fifth"):
        race = source("escape-" + life) / "pair14-player"
        frame = read(HERE / "choices.json")[life]["frame"] + 4
        packets = {p["frame"]: p for p in parsed(race, "packets.jsonl")}
        next_replies[life] = decision(race, packets, agent, frame)
    measurements = {
        "differences_between_lives": rows,
        "next_decision_after_left": next_replies,
    }
    output = HERE / "life-openings.json"
    if a.check:
        assert json.loads(json.dumps(measurements)) == read(output)
    else:
        output.write_text(json.dumps(measurements, indent=2) + "\n")
    print(
        {
            k: {metric: info["offset"] for metric, info in m.items()}
            for k, m in rows.items()
        }
    )
