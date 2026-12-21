"""Reread the complete published games and reconcile all registered crate comparisons."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from score import audit

HERE = Path(__file__).resolve().parent
CASES = {
    "original": ("baseline", "trial"),
    "smaller": ("smaller-installed", "smaller-trial"),
    "transfer": ("transfer-installed", "transfer-trial"),
}


def read(path):
    return json.loads(path.read_bytes())


def validate(directory, identity):
    archive = directory / "game.tar.gz"
    receipt = read(directory / "gateway.json")
    with archive.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == receipt["archive_sha256"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(archive) as original:
            original.extractall(root, filter="data")
        result = audit(root)
    assert (
        result == read(directory / "score.json")
        and result["notebook"] == identity == receipt["notebook"]
    )
    assert read(directory / "replayed.json") == dict(
        matching_prefix=result["replies"], first_change=None
    )
    return result


def summary(result):
    start = result["levels"][0]
    assert len(result["levels"]) == 1 and not result["transitions"]
    return dict(
        crates=start["crates"],
        best_parked=start["crates"] if result["win"] else start["max_parked"],
        win_s=result["win"]["seconds"] if result["win"] else None,
        first_all_parked_s=(start.get("first_all_parked") or {}).get("seconds"),
        frames_all_parked=start.get("frames_all_parked", 0),
        first_picture=start["first"],
        replies=result["replies"],
        rendered_frames=result["frames"],
        checked=result["controls_with_following_picture"],
    )


def comparisons():
    ids = read(HERE / "identity.json")
    games = {}
    for case, (left, right) in CASES.items():
        a, b = (
            validate(HERE / left, ids["installed"]),
            validate(HERE / right, ids["trial"]),
        )
        assert a["viewport"] == b["viewport"] and a["seed"] == b["seed"]
        assert a["levels"][0]["first"] == b["levels"][0]["first"]
        games[case] = dict(
            viewport=a["viewport"], installed=summary(a), trial=summary(b)
        )
    assert games["smaller"]["viewport"] != games["original"]["viewport"]
    assert (
        games["transfer"]["installed"]["crates"]
        != games["original"]["installed"]["crates"]
    )
    qualifies = all(
        v["trial"]["win_s"] is not None and v["installed"]["win_s"] is None
        for v in games.values()
    )
    return dict(games=games, qualifies_for_public_roster=qualifies)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = comparisons()
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
