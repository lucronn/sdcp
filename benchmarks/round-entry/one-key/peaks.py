"""Locate higher single readings and inspect the visible counter during confirmed timing trials."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import counter
from evidence import Recordings
from panel import digest, read
from summary import REGISTRATION


def camera(source, card, detect):
    assert digest(source / "pictures.json") == card["evidence"]["pictures.json"]
    keys = [key for packet in read(source / "pictures.json") for _, key in packet["recent"]]
    assert len(keys) == card["pictures"] == 1196

    def jpeg(frame):
        key = keys[frame - 1]
        data = (source / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    readings = [detect(jpeg(i)) for i in range(1, len(keys) + 1)]
    return keys, jpeg, readings


def examples(stream, score, limit, output):
    keys, jpeg, readings = stream
    samples = readings[:limit]
    assert counter.best(samples) == score
    peak = score["unconfirmed_peak"]
    assert peak > score["points"]
    index = next(i for i, pair in enumerate(samples, 1) if peak in pair)
    frames = {score["frame"] - 1, score["frame"], index - 1, index, index + 1}
    images = []
    for frame in sorted(frames):
        if not 1 <= frame <= limit:
            continue
        current, high = samples[frame - 1]
        images.append(dict(frame=frame, current=current, high=high, jpeg=keys[frame - 1]))
        if output is not None:
            output.mkdir(parents=True, exist_ok=True)
            with (output / f"{frame}.jpg").open("xb") as file:
                file.write(jpeg(frame))
    return dict(confirmed=score["points"], confirmed_frame=score["frame"],
                higher=peak, higher_frame=index, samples=images)


def trials(stream, feedback):
    """Describe the controller's intervals. A still picture alone cannot establish a life boundary."""
    _, _, readings = stream
    schedule = feedback["rhythms"]
    rows = []
    for start, following in zip(schedule, schedule[1:]):
        trial = following["previous"]
        if trial is None:
            continue
        a, b = start["delivered_start"], following["delivered_start"]
        assert 0 < a < b <= len(readings)
        assert all(trial[k] == start[k] for k in ("period_ms", "down_ms"))
        # Each observation depicts the instant just before that grid's input is applied.
        presses = [p["sent"] for p in feedback["presses"] if a < p["sent"] + 4 < b and p["purpose"] == "play"]
        gaps = sorted({(v - u) * 50 for u, v in zip(presses, presses[1:])})
        # Restrict this diagnostic to the current counter after it visibly holds at zero.
        # The HI counter can persist from an earlier attempt.
        prior = best = frame = zero = None
        for i, (current, _) in enumerate(readings[a:b], a + 1):
            if current is not None and current == prior:
                if current == 0 and zero is None:
                    zero = i
                if zero is not None and (best is None or current > best):
                    best, frame = current, i
            prior = current
        rows.append(dict(first_picture=a + 1, last_picture=b, period_ms=start["period_ms"],
                         down_ms=start["down_ms"], actual_gaps_ms=gaps, active_ms=trial["active_frames"] * 50,
                         confirmed_zero_frame=zero, best_current=best, confirmed_frame=frame,
                         next_period_ms=following["period_ms"]))
    assert len(rows) == feedback["confirmed"]
    return rows


def peaks(args):
    assert digest(args.folder / "registration.json") == REGISTRATION
    plan = read(args.folder / "registration.json")
    reader = counter.reader(args.cache / "bundle.js")
    recordings = Recordings(args.benchmarks)
    higher, intervals = {}, {}
    for game, case in plan["games"].items():
        folder = args.folder / "games" / game
        result = read(folder / "result.json")
        replay = read(folder / "replay.json")
        assert replay["result"] == digest(folder / "result.json")
        assert result["registration"] == REGISTRATION and result["game"] == game
        feedback = replay["replays"]["r28"]["feedback"]
        with TemporaryDirectory() as tmp:
            path = Path(tmp).resolve()
            archive = folder / "pictures.tar.xz"
            assert digest(archive) == result["archive"]["sha256"]
            recordings.restore(archive, case["order"], path)
            for role, card in result["players"].items():
                gaps = {s: row for s, row in card["scores"].items() if row["unconfirmed_peak"] is not None}
                inspect = role == "r28" and feedback.get("confirmed", 0) > 0
                if not gaps and not inspect:
                    continue
                stream = camera(path / role, card, reader)
                if inspect:
                    intervals[game] = trials(stream, feedback)
                for seconds, grade in gaps.items():
                    export = args.images / game / role / seconds if args.images else None
                    values = examples(stream, grade, int(seconds)*20 - 4, export)
                    higher.setdefault(game, {}).setdefault(role, {})[seconds] = values
    return dict(higher=higher, trials=intervals)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "cache", "folder"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--images", type=Path, help="new folder for the original camera JPEGs")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(peaks(parser.parse_args()), indent=2, allow_nan=False))
