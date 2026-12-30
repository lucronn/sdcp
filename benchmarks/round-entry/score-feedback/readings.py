"""Measure the player's reader against the independent referee on archived JPEGs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def measure(folder, card, judge):
    from agent import ScoreStrip
    from panel import digest, read

    assert digest(folder / "pictures.json") == card["evidence"]["pictures.json"]
    keys = [key for row in read(folder / "pictures.json") for _, key in row["recent"]]
    assert len(keys) == card["pictures"]

    def picture(index):
        key = keys[index]
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    frames = [((i + 1) / 20, picture(i)) for i in range(4)]
    reader = ScoreStrip.locate(frames, (640, 400))
    current, guessed = [], []
    counts = Counter()
    errors = []
    for i in range(len(keys)):
        data = picture(i)
        value = judge(data)[0]
        observed = reader.read(data) if reader else None
        current.append(value)
        guessed.append(observed)
        if value is None:
            counts["ungraded"] += 1
            counts["ungraded_with_reading"] += int(observed is not None)
        elif observed is None:
            counts["abstained"] += 1
        elif observed == value:
            counts["matched"] += 1
        else:
            counts["different"] += 1
            if len(errors) < 8:
                errors.append(dict(frame=i + 1, player=observed, referee=value))
    for i in range(1, len(keys)):
        if guessed[i] is None or guessed[i] != guessed[i - 1]:
            continue
        if None in current[i - 1:i + 1]:
            counts["ungraded_pairs"] += 1
        elif current[i - 1] == current[i] == guessed[i]:
            counts["matched_pairs"] += 1
        else:
            counts["different_pairs"] += 1
    records = []
    end = max(card["scores"], key=int)
    for record in card["scores"][end]["records"]:
        if record["counter"] == "score":
            frame = record["frame"]
            first, second = guessed[frame - 2:frame]
            records.append(dict(frame=frame, referee=record["points"], first=first, second=second))
    return dict(camera=card["ordered_requests"], box=list(reader.box) if reader else None,
                counts=dict(counts), differences=errors, records=records)


def development(args):
    from evidence import Recordings
    from panel import digest, read, DEVELOPMENT
    from counter import reader

    study = args.benchmarks / "round-entry/one-key"
    judge = reader(args.cache / "bundle.js")
    archive = Recordings(args.benchmarks)
    totals = Counter()
    examples, reports = [], {}
    for name in DEVELOPMENT:
        root = study / "calibration" / name
        result = read(root / "result.json")
        assert result["archive"] == digest(root / "pictures.tar.xz")
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            archive.restore(root / "pictures.tar.xz", result["players"], dest)
            for role, card in result["players"].items():
                sample = measure(dest / role, card, judge)
                reports[name + "/" + role] = sample
                totals.update(sample["counts"])
                if (role == "r28" and name in ("tappump", "upshot")) or (role == "periodic" and name == "revolvea"):
                    examples.extend(sample["records"])
    assert len(examples) == 16
    return dict(player=digest(args.modules / "agent.py"), samples=len(examples),
                recognized=sum(row["first"] == row["second"] == row["referee"] for row in examples),
                totals=dict(totals), cameras=reports)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks", "cache"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/one-key")]
    print(json.dumps(development(args), indent=2, allow_nan=False))
