"""Recheck both matched pairs and compare the known board with its original game."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import read, summary, validate
from score import near_point, photograph


def streams(directory):
    with tarfile.open(directory / "game.tar.gz") as archive:
        pictures = json.load(archive.extractfile("pictures.json"))
        rows = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
    images = {
        round(stamp * 20): key for row in pictures for stamp, key in row["recent"]
    }
    controls = {r["frame"]: (r["tool"], r["params"]) for r in rows}
    applied = {
        r["frame"]: (r["previous"]["run_frame"], r["previous"]["ok"]) for r in rows[1:]
    }
    return images, controls, applied


def count_matches(a, b, end):
    ticks = [k for k in a if k <= end]
    assert ticks == [k for k in b if k <= end]
    mismatches = [k for k in ticks if a[k] != b[k]]
    return dict(
        total=len(ticks),
        matched=len(ticks) - len(mismatches),
        first_difference=next(iter(mismatches), None),
    )


def visible_pushes(directory, images):
    """Find the frames where the player entered the previous position of a crate."""
    with (
        TemporaryDirectory() as tmp,
        tarfile.open(directory / "game.tar.gz") as archive,
    ):
        archive.extractall(tmp, filter="data")

        @lru_cache(maxsize=256)
        def picture(key):
            return photograph(Path(tmp) / "pictures" / (key + ".jpg"), key)

        last = picture(images[1])
        pushes = []
        for tick, key in images.items():
            current = picture(key)
            if current.get("won"):
                break
            if not near_point(last["player"], current["player"]) and any(
                near_point(current["player"], pos)
                for pos in last["gold"] + last["green"]
            ):
                pushes.append(tick)
            last = current
    return pushes


def known_prefix(role, new):
    old_dir = HERE.parent / ("transfer-" + role)
    old = read(old_dir / "score.json")
    new_dir = HERE / ("board-0-" + role)
    a, b = streams(old_dir), streams(new_dir)
    old_pushes = visible_pushes(old_dir, a[0])
    new_pushes = visible_pushes(new_dir, b[0])
    assert len(old_pushes) == old["levels"][0]["pushes"]
    assert len(new_pushes) == new["levels"][0]["pushes"]
    end = old_pushes[-1]
    same_push_frames = old_pushes == new_pushes
    request_end = end
    if role == "trial" and new["win"]:
        # The registered final action has different pictured outcomes by design.
        end = min(old_pushes[-1], new["win"]["frame"]) - 1
        request_end = new["win"]["request"]
        same_push_frames = old_pushes[:-1] == new_pushes
    images = count_matches(a[0], b[0], end)
    controls = count_matches(a[1], b[1], request_end)
    final_delivery = None
    if role == "trial" and new["win"]:
        original_tick = old["levels"][0]["first_all_parked"]["frame"]
        assert a[1][request_end][0] == "press_key"
        original_applied, ok = a[2][request_end + 4]
        final_delivery = (
            ok
            and original_applied == new["win"]["applied"]
            and request_end < original_applied <= original_tick <= request_end + 8
        )
    return dict(
        through_frame=end,
        last_original_push=old_pushes[-1],
        same_pre_banner_push_frames=same_push_frames,
        pictures=images,
        controls=controls,
        whole_minute_pictures=count_matches(a[0], b[0], max(a[0])),
        whole_minute_controls=count_matches(a[1], b[1], max(a[1])),
        same_final_delivery=final_delivery,
        matches=(
            images["matched"] == images["total"]
            and controls["matched"] == controls["total"]
            and same_push_frames
            and final_delivery is not False
        ),
    )


def compare():
    ids = read(HERE.parent / "identity.json")
    original = read(HERE.parent / "transfer-fixture.json")
    fixtures = [read(HERE / f"fixture-{i}.json") for i in range(2)]
    old_files = original["games"]["original"]["files"]
    for i, fixture in enumerate(fixtures):
        assert {k: v for k, v in fixture.items() if k != "games"} == {
            k: v for k, v in original.items() if k != "games"
        }
        files = fixture["games"]["original"]["files"]
        assert files.keys() == old_files.keys()
        assert {k for k in files if files[k] != old_files[k]} == (
            {"Sokoban.js", "constants.js"} if i else {"Sokoban.js"}
        )
    assert (
        fixtures[0]["games"]["original"]["files"]["Sokoban.js"]
        == fixtures[1]["games"]["original"]["files"]["Sokoban.js"]
    )
    boards, prefixes = [], {}
    for i in range(2):
        scores = {
            role: validate(HERE / f"board-{i}-{role}", digest)
            for role, digest in ids.items()
        }
        a, b = scores["installed"], scores["trial"]
        assert a["viewport"] == b["viewport"] == [1050, 880] and a["seed"] == b["seed"]
        assert a["levels"][0]["first"] == b["levels"][0]["first"]
        boards.append({role: summary(score) for role, score in scores.items()})
        if i == 0:
            prefixes = {
                role: known_prefix(role, score) for role, score in scores.items()
            }
    assert (
        boards[0]["installed"]["first_picture"]
        != boards[1]["installed"]["first_picture"]
    )
    wins = all(
        b["trial"]["win_s"] is not None and b["installed"]["win_s"] is None
        for b in boards
    )
    return dict(
        boards=boards,
        known_prefixes=prefixes,
        qualifies_for_public_roster=wins
        and all(p["matches"] for p in prefixes.values()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    value = compare()
    if parser.parse_args().check:
        assert value == read(HERE / "results.json")
    print(json.dumps(value, indent=2))
