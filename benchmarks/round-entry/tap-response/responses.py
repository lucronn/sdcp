"""Recheck the delay between a delivered tap and its first visible change."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent


def archives(benchmarks):
    from panel import DEVELOPMENT, digest, read
    from rematch import PREVIOUS

    earlier = benchmarks / "round-entry/one-key"
    study = benchmarks / "round-entry/score-feedback"
    assert digest(earlier / "registration.json") == PREVIOUS
    known = read(earlier / "registration.json")["names"]
    log = read(study / "repeat.json")
    assert set(known) == log["games"].keys() and log["previous"] == PREVIOUS
    for name in known:
        folder = study / "rematch" / name
        capture = read(folder / "capture.json")
        result = read(folder / "result.json")
        assert digest(folder / "result.json") == log["games"][name]["result"]
        assert result["capture"] == digest(folder / "capture.json")
        assert digest(folder / "pictures.tar.xz") == capture["archive"]["sha256"]
        yield name, folder, {"r29": result["player"]}
    for name in [*DEVELOPMENT, *known]:
        folder = earlier / ("calibration" if name in DEVELOPMENT else "games") / name
        table = read(folder / "result.json")
        assert table["game"] == name
        if name in DEVELOPMENT:
            pin = table["archive"]
        else:
            assert table["registration"] == PREVIOUS
            assert digest(folder / "result.json") == read(study / "rematch" / name / "result.json")["previous"]
            pin = table["archive"]["sha256"]
        assert digest(folder / "pictures.tar.xz") == pin
        yield name, folder, table["players"]


def camera(folder, card):
    from panel import digest, read

    assert all(digest(folder / name) == pin for name, pin in card["evidence"].items())
    frames, taps = [], []
    packets = read(folder / "pictures.json")
    turns = (json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines())
    last = None
    for index, (packet, row) in enumerate(zip(packets, turns, strict=True), 1):
        tick = 4 * index
        assert packet["frame"] == row["frame"] == tick
        assert row["fps"] == 20 and row["grid_frames"] == 4
        for n, (seconds, key) in zip(range(tick - 3, tick + 1), packet["recent"], strict=True):
            assert seconds == n / 20
            frames.append(key)
        if last is not None:
            assert row["previous"]["ok"] and row["previous"]["tool"] == last["tool"]
            if last["tool"] == "press_key":
                assert last["params"]["key"] == "Space" and packet["held"]["keys"] == ["Space"]
                if last["params"].get("hold_ms", 100) == 100:
                    taps.append(tick)
        last = row
    assert len(frames) == card["pictures"] == 4 * card["steps"]
    return frames, taps


def response(folder, strip):
    def picture(key):
        jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        with Image.open(BytesIO(jpeg)) as image:
            assert image.size == (640, 400) and image.format == "JPEG"
            image.draft("L", (160, 100))
            return image.convert("L").resize((160, 100), Image.Resampling.BOX)

    before, *later = map(picture, strip)
    assert len(later) == 4
    for elapsed, after in enumerate(later, 1):
        if sum(ImageChops.difference(before, after).histogram()[16:]) >= 3:
            return elapsed
        before = after
    return None


def measured_turn(folder, strip):
    """Ask the player only about the two pictures, withholding the labels and timing."""
    from agent import BoardTurn, RingBoard

    def picture(key):
        return (folder / "pictures" / (key + ".jpg")).read_bytes()

    before = RingBoard.read(picture(strip[0]))
    if before is None:
        return None
    after = RingBoard.read(picture(strip[-1]), before.incoming)
    turn = BoardTurn.learn(before, after)
    if turn is not None:
        return dict(center=list(turn.center), direction=turn.direction, pieces=len(before.pieces))


def measure(benchmarks):
    from evidence import Recordings
    from panel import digest

    review = HERE / "review.csv"
    with review.open(newline="") as file:
        rows = list(csv.DictReader(file))
    labels = {(row["before"], row["after"]): row for row in rows}
    assert len(labels) == len(rows)
    openings, pairs, examples = {}, {}, {}
    archive = Recordings(benchmarks)
    for name, folder, players in archives(benchmarks):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            archive.restore(folder / "pictures.tar.xz", players, root)
            for role in ("once", "r28", "periodic", "r29"):
                if role not in players:
                    continue
                source = root / role
                frames, taps = camera(source, players[role])
                if role == "once":
                    assert taps == [8]
                    openings[name] = response(source, frames[7:12])
                for tick in taps[1:]:
                    if tick + 4 > len(frames):
                        continue
                    strip = frames[tick - 1:tick + 4]
                    key = strip[0], strip[4]
                    quiet = tick >= 21 and len(set(frames[tick - 21:tick])) == 1
                    if not quiet and labels.get(key, {}).get("visible_change") != "continued_play":
                        continue
                    label = labels[key]
                    delay = response(source, strip)
                    fitted = measured_turn(source, strip)
                    assert (fitted is not None) == (label["visible_change"] == "rotation")
                    where = [name, role, tick]
                    if key not in pairs and key not in examples:
                        assert where == [label["game"], label["player"], int(label["frame"])]
                    if quiet:
                        sample = pairs.setdefault(key, dict(change=label["visible_change"], delay=delay,
                                                            turn=fitted, presses=[]))
                        assert sample["delay"] == delay and sample["turn"] == fitted
                        sample["presses"].append(where)
                    else:
                        assert len(set(frames[tick - 5:tick])) == 1
                        examples.setdefault(key, dict(press=where, delay=delay))
    assert pairs.keys() | examples.keys() == labels.keys()
    assert len(openings) == 12 and set(openings.values()) == {2}
    assert {e["delay"] for e in examples.values()} == {1, 2}
    counts = Counter((s["change"], s["delay"]) for s in pairs.values())
    assert counts == {("game_over_cleared", 2): 66, ("rotation", 1): 12, ("no_change", None): 3}
    return dict(review=digest(review), agent=digest(Path(agent.__file__)),
                fps=20, first_change_after_start=openings,
                total_taps=sum(len(s["presses"]) for s in pairs.values()), distinct=len(pairs),
                seconds_still=1, observations=list(pairs.values()), shorter_examples=list(examples.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "modules", "kit"):
        parser.add_argument(field, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent

    assert Path(agent.__file__).resolve().parent == args.modules
    sys.path[:0] = [str(args.benchmarks / "round-entry" / d) for d in ("one-key", "score-feedback")]
    print(json.dumps(measure(args.benchmarks), indent=2))
