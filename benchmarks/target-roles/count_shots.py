"""Count requested shots before and after the eighth visible point in each aiming game."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


def inspect(folder):
    grades = json.loads((folder / "results.json").read_bytes())
    manifest = (folder / "registration.json").read_bytes()
    assert grades["registration"] == sha256(manifest).hexdigest()
    settings = json.loads(manifest)
    records = {}
    for name, case in settings["cases"].items():
        if case["proof"][0][1] != "click":
            continue
        report = grades["games"][name]["players"]["trial"]
        assert report["notebook"] == settings["books"]["trial"]
        data = (folder / "pairs" / (name + "-trial") / "turns.jsonl").read_bytes()
        assert sha256(data).hexdigest() == report["evidence"]["turns.jsonl"]
        clicks = [row["frame"] for row in map(json.loads, data.splitlines()) if row["tool"] == "click"]
        assert len(clicks) == report["calls"].get("click", 0)
        events = report["events"]
        assert [e["score"] for e in events] == list(range(1, report["score"] + 1))
        full = events[-1]["frame"] if report["score"] == 8 else None
        after = sum(tick >= full for tick in clicks) if full is not None else 0
        records[name] = dict(title=case["registry"]["title"], points=report["score"],
                             eighth_point_frame=full, clicks_before_full=len(clicks) - after,
                             clicks_after_full=after, click_frames=clicks)
    return dict(registration=grades["registration"], games=records)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(inspect(args.folder), indent=2))
