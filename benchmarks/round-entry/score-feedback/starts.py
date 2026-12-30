"""Explain score attribution using the first four pictures after each recorded start."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def inspect_starts(folder, card, trace, judge):
    from agent import ScoreStrip
    from panel import digest, read

    pictures = folder / "pictures.json"
    assert digest(pictures) == card["evidence"]["pictures.json"]
    keys = [key for row in read(pictures) for t, key in row["recent"]]
    assert len(keys) == card["pictures"] == 1196

    def jpeg(tick):
        assert 1 <= tick <= len(keys)
        key = keys[tick - 1]
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    detector = ScoreStrip.locate([(t / 20, jpeg(t)) for t in range(1, 5)], (640, 400))
    assert (list(detector.box) if detector else None) == trace["digits"]["box"]
    launches = {p["sent"] + 4 for p in trace["presses"] if p["purpose"] in ("start", "retry")}
    rows = []
    for attempt in trace["schedules"]:
        frame = attempt["launch"]
        assert frame in launches and frame + 4 <= attempt["choice"]
        # The picture at the delivery tick still shows the previous score.
        fresh = [jpeg(t) for t in range(frame + 1, frame + 5)]
        current = [detector.read(data) if detector else None for data in fresh]
        pair = attempt["zero"]
        peak = attempt["peak"]
        if pair is not None:
            assert pair["frame"] >= frame + 2 and peak is not None
        rows.append(dict(delivered=frame, before=judge(jpeg(frame))[0],
                         next_four=current, referee=[judge(data)[0] for data in fresh],
                         zero_pair=pair["frame"] if pair else None, peak=peak["value"] if peak else None,
                         committed="committed" in attempt))
    return rows


def inspect(args):
    from counter import reader
    from evidence import Recordings
    from panel import digest, read

    root = args.folder
    assert digest(root / "registration.json") == args.pin
    plan = read(root / "registration.json")
    assert digest(root / "freeze.json") == plan["freeze"]
    freeze = read(root / "freeze.json")
    actor = freeze["players"]["r29"]
    assert all(digest(args.modules / name) == pin for name, pin in actor["modules"].items())
    assert digest(args.cache / "bundle.js") == freeze["bundle"]
    judge = reader(args.cache / "bundle.js")
    archive = Recordings(args.benchmarks)
    games = {}
    for name in plan["names"]:
        data = root / "games" / name
        result = read(data / "result.json")
        replay = read(data / "replay.json")
        assert result["game"] == replay["game"] == name and result["registration"] == args.pin
        assert replay["result"] == digest(data / "result.json")
        card = result["players"]["r29"]
        assert card["notebook"] == actor["notebook"] and card["agent"] == actor["modules"]["agent.py"]
        facts = replay["replays"]["r29"]
        assert facts["matched"] == 299 and facts["requests"] == card["ordered_requests"]
        path = data / "pictures.tar.xz"
        assert digest(path) == result["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            assert archive.restore(path, result["order"], dest) == result["archive"]["pictures"]
            rows = inspect_starts(dest / "r29", card, facts["feedback"], judge)
        games[name] = dict(replay=digest(data / "replay.json"), starts=rows,
                           without_zero_pair=sum(row["zero_pair"] is None for row in rows))
    return dict(registration=args.pin, notebook=actor["notebook"], games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "cache", "modules", "folder"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/one-key")]
    print(json.dumps(inspect(args), indent=2, allow_nan=False))
