"""Find skipped turns and the first camera and control differences in the two Mac stock archives."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent


def recorded(archive, game):
    with tarfile.open(archive) as bundle:
        with bundle.extractfile(f"current/{game}/turns.jsonl.gz") as stream:
            rows = map(json.loads, gzip.decompress(stream.read()).splitlines())
    return {row["frame"]: row for row in rows}


def compare(previous, trial):
    scores = json.loads((HERE / "mac-stock.json").read_bytes())["games"]
    mismatches = {}
    for game, score in scores.items():
        if score["qualifies"]:
            continue
        before, after = (recorded(path, game) for path in (previous, trial))
        common = sorted(before.keys() & after.keys())
        missing = sorted(before.keys() - after.keys())
        assert set(before) == set(range(4, 600, 4)) and len(after) == score["trial"]["turns"]
        different_inputs = [f for f in common if before[f]["image_sha256"] != after[f]["image_sha256"]]
        different_moves = [f for f in common if (before[f]["tool"], before[f]["params"]) !=
                                                  (after[f]["tool"], after[f]["params"])]
        assert len(common)-len(different_inputs) == score["matching_pictures"]
        assert len(common)-len(different_moves) == score["matching_controls"]
        clocks = []
        for earlier, later in zip(sorted(after), sorted(after)[1:]):
            if later-earlier > 4:
                clocks.append(dict(frame=earlier, next_frame=later,
                                   previous_ms=before[earlier]["relay_ms"], trial_ms=after[earlier]["relay_ms"]))
        mismatches[game] = dict(missing_frames=missing, clocks_before_gaps=clocks,
                                first_different_picture=next(iter(different_inputs), None),
                                first_different_move=next(iter(different_moves), None),
                                previous_points=score["installed"]["value"], trial_points=score["trial"]["value"])
    return dict(archives={r: sha256(p.read_bytes()).hexdigest() for r,p in (("previous", previous), ("trial", trial))},
                differences=mismatches)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("previous", type=Path)
    cli.add_argument("trial", type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.previous, args.trial), indent=2))
