"""Recount pictured rounds from original JPEGs, independently of the participant."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import groupby, pairwise
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "one-new-light"))
from score import PADS, difference, header, pads, patch, read, read_game
from stage_boards import CASES, GOAL

BOX = {"added": [-175, 67, 175, 107], "replayed": [-215, 82, 215, 120],
       "third": [-230, 57, 230, 125], "paired": [-250, 18, 250, 80]}


def source(case):
    game = CASES[case][0]
    return game if game in ("added", "replayed", "third") else "paired"


def digest(data):
    return sha256(data).hexdigest()


def intervals(rows):
    for value, items in groupby(rows, key=lambda r: r[1]):
        group = list(items)
        yield group[0][0], group[-1][0], value


def evaluate(folder, case, role, labels, builds, description=GOAL):
    frames, turns, practice = read_game(folder, description)
    assert builds[role]["notebook"] == practice["notebook_sha256"]
    images = folder / "pictures"
    with Image.open(images / (frames[0][1] + ".jpg")) as im:
        points = pads(im)
        idle = [patch(im, p) for p in points]
        opening = im.copy()
    state = {}
    for key in {k for _, k in frames}:
        path = images / (key + ".jpg")
        assert digest(path.read_bytes()) == key
        with Image.open(path) as im:
            title = digest(header(im, BOX[source(case)]).tobytes())
            level = labels[title]
            changed = tuple(k for k, point, initial in zip(PADS, points, idle)
                            if difference(patch(im, point), initial) >= 45)
            state[key] = level, changed
    levels = [(i, state[k][0]) for i, k in frames]
    lights = [(i, state[k][1]) for i, k in frames]
    spans = list(intervals(levels))
    assert all(b - a >= 1 for a, b, _ in spans), spans
    numbered = [(a, b, lev) for a, b, lev in spans if isinstance(lev, int) and lev > 0]
    assert [n for _, _, n in numbered] == list(range(1, len(numbered) + 1))
    clicks = []
    for turn, after in pairwise(turns):
        ack = after["previous"]
        assert ack["ok"] is True and ack["tool"] == turn["tool"]
        assert not any(ack.get(k) for k in ("error", "dropped", "replaced", "notice"))
        if turn["tool"] != "click":
            continue
        f = turn["frame"]
        assert f < ack["run_frame"] <= after["frame"]
        dest = turn["params"]["x"], turn["params"]["y"]
        inside = [pad for pad, (x, y), rgb in zip(PADS, points, idle)
                  if abs(dest[0] - x) < opening.width * .11 and abs(dest[1] - y) < opening.height * .11
                  and difference(patch(opening, dest), rgb) < 16]
        pad, = inside
        clicks.append(dict(request=f, applied=ack["run_frame"], pad=pad))
    history, rounds, formats = [], [], set()
    for a, b, level in numbered:
        responses = [x for x in clicks if a <= x["request"] <= b]
        stop = responses[0]["request"] if responses else b
        cues = []
        for start, end, value in intervals(lights[a - 1:stop]):
            if value:
                cues.append(dict(start=start, end=end, pads=list(value)))
        single = all(len(c["pads"]) == 1 and c["end"] > c["start"] for c in cues)
        shown = [c["pads"][0] for c in cues] if single else []
        expected = None
        if len(shown) == level and shown[:-1] == history:
            expected = shown
            if level > 1:
                formats.add("full replay")
        elif len(shown) == 1 and len(history) == level - 1:
            expected = history + shown
            if level > 1 and (shown[0] != history[0] or responses):
                formats.add("single addition")
        advanced = level < len(numbered)
        played = [x["pad"] for x in responses]
        if advanced:
            assert expected is not None and played == expected, (folder.name, level, expected, played, cues)
            assert cues[-1]["end"] < responses[0]["request"]
            history = expected
        rounds.append(dict(level=level, first=a, last=b, cues=cues, accepted=responses, advanced=advanced))
    assert sum(len(row["accepted"]) for row in rounds) == len(clicks)
    return dict(opening=frames[0][1], seed=practice["seed"], frames=len(frames), responses=len(turns),
                completed=sum(r["advanced"] for r in rounds), accepted_clicks=len(clicks),
                last_unacknowledged=turns[-1]["params"] if turns[-1]["tool"] == "click" else None,
                observed_formats=sorted(formats), headings=spans, rounds=rounds)


def measure(root):
    labels, builds = read(HERE / "labels.json"), read(HERE / "builds.json")
    cases = {}
    for case in CASES:
        pair = {r: evaluate(root / (case + "-" + r), case, r, labels, builds)
                for r in ("release", "trial")}
        assert all(pair["release"][k] == pair["trial"][k] for k in ("opening", "seed", "frames", "responses"))
        cases[case] = pair
    controlled = ("only-new", "show-all", "ambiguous")
    assert len({cases[c]["trial"]["opening"] for c in controlled}) == 1
    clear = all(cases[c]["trial"]["completed"] >= 3 and cases[c]["trial"]["completed"] > cases[c]["release"]["completed"]
                for c in controlled[:2])
    unclear = cases["ambiguous"]["trial"]
    second = unclear["rounds"][1]
    withheld = (unclear["completed"] == 1 and not second["accepted"] and not unclear["last_unacknowledged"]
                and len(second["cues"]) == 1 and second["cues"][0]["pads"] == unclear["rounds"][0]["cues"][0]["pads"])
    formats = set()
    for c in ("added-fresh", "replay-fresh", "third"):
        if cases[c]["trial"]["completed"] >= 3:
            formats.update(cases[c]["trial"]["observed_formats"])
    return dict(cases=cases, controlled_clear_passed=clear, ambiguous_passed=withheld,
                independent_both_presentations_passed=formats == {"single addition", "full replay"})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    report = measure(args.records)
    dest = HERE / "results.json"
    if args.write:
        dest.write_text(json.dumps(report, indent=2) + "\n")
    else:
        assert json.loads(json.dumps(report)) == read(dest)
    for case, pair in report["cases"].items():
        print(case, *(pair[r]["completed"] for r in ("release", "trial")), pair["trial"]["observed_formats"])
