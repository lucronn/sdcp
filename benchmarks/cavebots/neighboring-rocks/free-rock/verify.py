"""Reconcile the first changed control, original pictured payments, digs and battle intervals."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compact import check, read
from survey import CAVE_BLOCK_PROBES, applied, cave_ink, cave_rock, grid_kind, readers


def rows(study):
    data = gzip.decompress((study / "turns.jsonl.gz").read_bytes())
    return {r["frame"]: r for r in map(json.loads, data.splitlines())}


def board(path, expected):
    assert sha256(path.read_bytes()).hexdigest() == expected
    with Image.open(path) as im:
        assert im.size == (1600, 900)
        im.draft("RGB", (480, 270))
        return im.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)


def number(view, x):
    return readers()[1](cave_ink(view.crop((x, 498, x + 80, 526))), 0)


def score(study, trial):
    counts = check(study)
    turns = rows(study)
    practice = read(study / "practice.json")
    receipt = read(study / "gateway.json")
    assert receipt["notebook"] == practice["notebook_sha256"]
    assert receipt["steps"] == receipt["cadence"]["replies"] == len(turns)
    assert not receipt["action_errors"] and not practice["agent_errors"]
    assert all(
        not receipt["cadence"][s]
        for s in ("refused", "replaced", "dropped", "reloads", "relaunches")
    )
    survival = practice["cave_survival"]["best_battle_hud_interval"]
    span = range(survival["start_frame"], survival["end_frame"] + 1, 4)
    assert all(turns[f].get("cave_scene") == "battle" for f in span)
    assert survival["duration_s"] == (span[-1] - span[0]) / 20
    for side, f in (("start", span[0]), ("end", span[-1])):
        assert survival["images"][side]["sha256"] == turns[f]["image_sha256"]
    builds = practice["cave_builds"]["verified"]
    for event in builds:
        f, a, b = (event[k] for k in ("frame", "applied_frame", "observed_frame"))
        assert turns[f]["key"] == "q" and turns[f]["tool"] == "press_key"
        assert a == f + 4 and applied(turns[f], turns[a]) and f < a <= b
        assert turns[f]["cave_build_offer"]["recipe"] == event["recipe"]
        assert turns[b]["cave_build_spend"] == event
        assert event["stone"] - event["cost"] == event["stone_after"]
        if trial:
            for frame, value in ((f, event["stone"]), (b, event["stone_after"])):
                view = board(
                    study / f"building-{frame}.jpg", turns[frame]["image_sha256"]
                )
                assert number(view, 749) == value
    if trial:
        assert practice["cave_digs"]["excavated"] == counts["updated"]
    return dict(
        replies=counts["decisions"],
        dig_requests=sum("dig_click" in row for row in turns.values()),
        digs=counts["updated"],
        buildings=len(builds),
        battle_s=survival["duration_s"],
        gateway_score=receipt["parquet"]["score"],
    )


def report():
    games = {}
    for month in ("september", "may"):
        installed, trial = HERE.parent / month, HERE / month
        old, new = rows(installed), rows(trial)
        assert list(old) == list(new)
        changes = [
            f
            for f in old
            if (old[f]["tool"], old[f]["params"]) != (new[f]["tool"], new[f]["params"])
        ]
        replay = read(trial / "replayed.json")
        match = min(changes) // 4 - 1 if changes else len(old)
        assert match == replay["matching_prefix"]
        same_images = [old[f]["image_sha256"] == new[f]["image_sha256"] for f in old]
        assert all(same_images[: match + 1])
        if changes:
            f = changes[0]
            assert replay["first_change"]["picture"] == new[f]["image_sha256"]
            assert replay["first_change"]["recorded"] == [
                old[f]["tool"],
                old[f]["params"],
            ]
            assert replay["first_change"]["replayed"] == [
                new[f]["tool"],
                new[f]["params"],
            ]
        games[month] = dict(
            installed=score(installed, False),
            trial=score(trial, True),
            matching_prefix=match,
            differing_controls=len(changes),
            matching_decision_pictures=sum(same_images),
        )
    old = rows(HERE.parent / "september")
    packets = json.loads(
        gzip.decompress((HERE.parent / "september/pictures.json.gz").read_bytes())
    )
    images = {round(t * 20): key for p in packets for t, key in p["recent"]}
    point = (428, 284)
    observations = []
    for tick in (1499, 1500, 1532, 1620):
        view = board(HERE / f"core-{tick}.jpg", images[tick])
        x, y = point
        nfree = sum(
            cave_rock(view.getpixel((x + dx, y + dy))) == "free"
            for dx, dy in CAVE_BLOCK_PROBES
        )
        observations.append(
            dict(
                frame=tick,
                free_votes=nfree,
                kind=grid_kind(view, point)[0],
                energy=number(view, 123),
                stone=number(view, 749),
            )
        )
    assert observations[0]["kind"] != "free" and observations[1]["kind"] == "free"
    assert observations[1]["free_votes"] == 3 and observations[1]["energy"] == 2
    assert all(r["stone"] == 15 for r in observations)
    assert old[1500]["params"] == {"x": 713, "y": 473} and old[1500]["tool"] == "click"
    assert old[1620]["tool"] != "skip" and all(
        old[f]["tool"] == "skip" for f in range(1504, 1620, 4)
    )
    sep, may = (games[m]["trial"] for m in ("september", "may"))
    september_ok = (
        games["september"]["matching_prefix"] == 374
        and sep["replies"] == 599
        and sep["digs"] >= 19
        and sep["buildings"] >= 1
        and sep["battle_s"] >= 119
        and (sep["digs"] > 19 or sep["buildings"] > 1)
    )
    may_ok = (
        may["replies"] == 599
        and may["digs"] >= 20
        and may["buildings"] >= 4
        and may["battle_s"] >= 119
    )
    return dict(
        games=games,
        core_pictures=observations,
        september_qualified=september_ok,
        may_qualified=may_ok,
        independent_pair_eligible=september_ok and may_ok,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = report()
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
