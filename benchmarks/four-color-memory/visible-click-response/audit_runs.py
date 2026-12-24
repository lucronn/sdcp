"""Score organizer games with the existing photographed-level and click-echo audit."""
from argparse import ArgumentParser
from itertools import pairwise
import json
from pathlib import Path
from statistics import median
import sys

from PIL import Image

from practice import CASES, HERE, FAMILY
PRIOR = FAMILY / "first-turn/pad-surfaces"
sys.path.insert(0, str(PRIOR))
from compare import labels, read, registered_case
from audit_camera import centers, differs, swatch


def response_timing(folder, row):
    """Independently read the full-size pixels at each next click request."""
    with Image.open(folder / "pictures" / (row["opening"] + ".jpg")) as picture:
        idle = {p: swatch(picture, xy) for p, xy in centers(row["opening_pads"]).items()}
    camera = {round(t*20): key for packet in read(folder/"pictures.json") for t, key in packet["recent"]}
    readings = {}
    observations = []
    for turn in row["rounds"]:
        if not turn["completed"]:
            continue
        positions = centers(row["round_pads"][turn["level"]])
        waits = []
        for index, (prior, following) in enumerate(pairwise(turn["answers"])):
            tick = following["requested"]
            jpeg = camera[tick]
            key = (turn["level"], jpeg)
            if key not in readings:
                with Image.open(folder / "pictures" / (jpeg + ".jpg")) as pic:
                    readings[key] = [p for p, xy in positions.items() if differs(swatch(pic, xy), idle[p])]
            visible = readings[key]
            assert prior["applied"] <= turn["echo_frames"][index] <= tick
            assert not visible or visible == [prior["target"]]
            assert following["target"] not in visible
            waits.append(dict(frame=tick, earlier=prior["target"], next=following["target"],
                              earlier_still_lit=bool(visible), gap_frames=tick-prior["requested"]))
        clicks = turn["answers"]
        observations.append(dict(level=turn["level"], answer_frames=clicks[-1]["requested"]-clicks[0]["requested"],
                                 transitions=waits))
    return observations


def score(root, cases):
    builds = read(HERE/"builds.json")
    titles = labels() | read(HERE.parent/"four-sampled-colors/headings.json") | read(HERE/"headings.json")
    groups = {}
    for case in cases:
        mode, viewport, _, _, roles = CASES[case]
        group = {}
        for role in roles:
            directory = root / (case + "-" + role)
            result = registered_case(directory, mode, role, titles, builds, seconds=120)
            with Image.open(directory / "pictures" / (result["opening"] + ".jpg")) as first:
                assert list(first.size) == viewport
            entries = response_timing(directory, result) if result["completed"] else []
            transitions = [pair for turn in entries for pair in turn["transitions"]]
            distinct = [pair["gap_frames"] for pair in transitions if pair["earlier"] != pair["next"]]
            group[role] = dict(verified_rounds=result["completed"], seed=result["seed"], opening=result["opening"],
                               frames=result["frames"], decisions=result["decisions"],
                               distinct_median_ms=median(distinct)*50 if distinct else None,
                               while_lit=sum(t["earlier_still_lit"] for t in transitions),
                               verified_clicks=sum(len(r["answers"]) for r in result["rounds"] if r["completed"]),
                               rounds=entries, audit=result)
        assert len({(v["seed"], v["opening"]) for v in group.values()}) == 1
        groups[case] = group
    return groups


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("cases", nargs="+", choices=CASES)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    result = score(args.root, args.cases)
    if args.output:
        args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
    for case, pair in result.items():
        print(case, {role: [game[k] for k in ("verified_rounds","verified_clicks","distinct_median_ms","while_lit")]
                     for role, game in pair.items()})
