"""Count visible MORTAR departures from delivered releases in the first 40 seconds."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


live = run_path(str(Path(__file__).with_name("live.py")))
read = live["read"]
END = 40 * 20


def trace(folder, card, args):
    """Use accepted key programs and the timestamps on the organizer's original JPEGs."""
    wires, pictures, releases = sha256(), {}, []
    prior = None
    for turn, wire, obs, _, _ in args.library["requests"](args, folder, card):
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        if prior and prior["tool"] == "press_key":
            receipt = obs["last_action"]
            assert receipt["tool"] == "press_key" and receipt["ok"] and not receipt.get("refused")
            down = obs["program"][0]
            assert down["keys"] == ["Space"] and down["start_frame"] == receipt["frame"] == obs["frame"]
            start, stop = down["start_frame"], down["end_frame"]
            assert (stop - start) * 50 == prior["params"]["hold_ms"]
            if prior["frame"] > 4 and stop + 4 <= END:
                releases.append((start, stop))
        for seconds, jpg in (*obs["history"], *obs["frames"]):
            tick = round(seconds * 20)
            assert tick / 20 == seconds and tick not in pictures
            pictures[tick] = jpg
        prior = turn
    assert wires.hexdigest() == card["ordered_requests"]
    return measure(pictures, releases)


def red(jpg):
    with Image.open(BytesIO(jpg)) as image:
        assert image.size == (640, 400)
        rgb = np.asarray(image.resize((320, 200), Image.Resampling.NEAREST), dtype=np.int16)
    r, g, b = rgb.transpose(2, 0, 1)
    return (r - g > 85) & (r - b > 40)


def departure(frames, up):
    """A new solid bar must rise from the launcher in four consecutive pictures."""
    boxes = []
    for tick in range(up + 1, up + 5):
        y, x = np.where(red(frames[tick])[145:185])
        if not len(x):
            continue
        left, right = int(x.min()), int(x.max()) + 1
        height = int(np.ptp(y)) + 1
        # At launch the lower edge can still overlap the gray base.
        assert 9 <= height <= 13 and 3 * len(x) >= 2 * height * (right - left), tick
        boxes.append((left, right, int(y.max()) + 145))
    if not boxes:
        return None
    assert len(boxes) == 4 and boxes[0][2] >= 177, up
    for (l, r, y), (left, right, bottom) in pairwise(boxes):
        assert abs(left - l) <= 1 and abs(right - r) <= 1 and 3 <= y - bottom <= 9, up
    return boxes[-1]


def measure(frames, releases):
    """Track the last bar in its own columns so other red objects do not imply overlap."""
    events = []
    clear = 0
    for down, up in releases:
        busy = up < clear
        box = departure(frames, up)
        width = None
        if box:
            left, right, bottom = box
            width = right - left
            clear = up + 5
            while clear < END:
                lane = red(frames[clear])[:bottom, left:right]
                rows = np.flatnonzero(lane.mean(axis=1) >= 0.8)
                if not len(rows) or not 3 <= bottom - rows[-1] <= 9:
                    break
                bottom = int(rows[-1])
                clear += 1
        events.append(dict(release=up, hold=up - down, previous_visible=busy, width=width))
    return events


def counts(trials):
    rows = [event for trial in trials for event in trial]
    successful = [[e["release"] for e in trial if e["width"]] for trial in trials]
    gaps = [b - a for shots in successful for a, b in pairwise(shots)]
    long = [e for e in rows if e["hold"] == 20]
    groups = {}
    for label, occupied in (("occupied", True), ("clear", False)):
        subset = [e for e in long if e["previous_visible"] == occupied]
        groups[label] = dict(releases=len(subset), departures=sum(bool(e["width"]) for e in subset))
    return dict(releases=len(rows), departures=sum(map(len, successful)), one_second=groups,
                median_gap_frames=median(gaps) if gaps else None, gaps_frames=dict(sorted(Counter(gaps).items())))


def check(args):
    args.rounds = args.benchmarks / "round-entry"
    args.study = args.rounds / "release-aim"
    args.panel = read(args.study / "episodes/summary.json", live["capture"]["PANEL"])
    args.library = run_path(str(args.rounds / "first-round/replay.py"))
    sys.path[:0] = [str(args.kit), str(args.rounds / "one-key")]
    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    trials = {"r45": {}}
    if args.output:
        panel = read(args.output / "episodes/summary.json")
        assert panel["previous"] == live["capture"]["PANEL"]
        trials["r46"] = {}
    for delay in live["DELAYS"]:
        folder, old, ref = live["original"](args, "mortar", delay)
        cameras = {"r45": (folder, old, old["order"], "candidate")}
        if args.output:
            row, = (r for r in panel["ordinary"] + panel["delayed"]
                    if r["game"] == "mortar" and r["delay_ms"] == delay)
            new = args.output / "episodes/mortar" / str(delay)
            card = read(new / "capture.json", row["capture"])
            assert card["prior_capture"] == ref["capture"] and card["archive"]["sha256"] == row["archive"]
            assert card["players"]["r46"]["notebook"] == panel["players"]["r46"]
            cameras["r46"] = new, card, ["r46"], "r46"
        for revision, (path, card, roles, role) in cameras.items():
            with TemporaryDirectory() as tmp:
                root = Path(tmp) / "camera"
                live["restore"](reader, path / "pictures.tar.xz", card["archive"], roles, root)
                events = trace(root / role, card["players"][role], args)
                trials[revision][delay] = dict(**counts([events]), events=events)
    return {rev: dict(total=counts([row["events"] for row in rows.values()]), delays_ms=rows)
            for rev, rows in trials.items()}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("output", type=lambda path: Path(path).resolve(), nargs="?",
                     help="Packed R46 study directory containing episodes/")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
