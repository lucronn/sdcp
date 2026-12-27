"""Check the same 580 ms forecasts with two independent pilots on one original camera."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from math import dist
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tracking import (SELECTED, decode, errors, follow, forecast, load_agent, load_original,
                      read, same_controls, verify_kit)


def camera(case, cache):
    if case in ("d", "g", "h"):
        return load_original(cache, case)
    from games import recording
    from verify_pairs import unpack
    with recording(case, cache) as archive:
        raw, pictures = unpack(archive, case)["selected"]
    receipt = json.loads(raw["practice.json"])
    expected = read(HERE.parent / "results.json")["pairs"][case]["selected"]
    assert receipt["seed"] == expected["seed"]
    assert receipt["notebook_sha256"] == expected["notebook"] == read(SELECTED / "package.json")["notebook"]
    return decode(raw, pictures)


def compare(rows, shots, original, previous, trial):
    excluded = Counter()
    tracks = []
    diffs = []
    for obs, saved in rows:
        target = forecast(original, obs, saved)
        old = previous.step(obs, [])
        new = trial.step(obs, [])
        same_controls(saved, old)
        changed = same_controls(dict(tool=old.tool, params=old.params), new)
        if changed:
            assert target and target[1] == .58
            for a, b in zip(old.params["steps"], new.params["steps"], strict=True):
                assert a["x"] == b["x"] and 0 <= b["y"] < 900
            diffs.append(obs.frame)
        if target is None or target[1] != .58:
            excluded["other_reply_or_lead"] += 1
            continue
        (located, reason) = follow(shots, obs.frame, *target)
        if reason:
            excluded[reason] += 1
            continue
        future, _ = located
        a, b = old.params["steps"][0], new.params["steps"][0]
        assert a["x"] == b["x"]
        tracks.append(dict(frame=obs.frame, changed=changed, x=a["x"], previous_y=a["y"], trial_y=b["y"],
                           observed=[round(v, 2) for v in future], previous_error=dist((a["x"], a["y"]), future),
                           trial_error=dist((b["x"], b["y"]), future)))
    assert len(rows) == len(tracks) + sum(excluded.values())
    stats = {role: errors(tracks, role + "_error") for role in ("previous", "trial")}
    for row in tracks:
        for field in ("previous_error", "trial_error"):
            row[field] = round(row[field], 4)
    return dict(commands=len(rows), changed_commands=diffs, excluded=dict(excluded), readable=len(tracks),
                changed_readable=sum(t["changed"] for t in tracks), **stats, tracks=tracks)


def report(case, kit, selected, previous, trial, cache):
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled")
    verify_kit(kit)
    sys.path[:0] = [str(selected), str(kit)]
    releases = (read(SELECTED / "package.json"), read(HERE.parent / "package.json"), read(HERE / "package.json"))
    assert releases[0]["source"] == releases[1]["parent"] and releases[1]["source"] == releases[2]["parent"]
    players = [load_agent(folder, release, f"motion_{name}").Agent()
               for folder, release, name in zip((selected, previous, trial), releases,
                                                ("original", "fractional", "turn"), strict=True)]
    try:
        data = compare(*camera(case, cache), *players)
    finally:
        for player in players:
            if player.frame_decoder:
                player.frame_decoder.shutdown()
    if case in ("d", "g", "h"):
        baseline = read(HERE.parent / (case + ".json"))
        raw = (HERE.parent / f"{case}-tracks.jsonl").read_bytes()
        assert sha256(raw).hexdigest() == baseline["samples_sha256"]
        old = [r for r in map(json.loads, raw.splitlines()) if r["lead"] == .58]
        assert data["previous"] == baseline["by_lead"]["0.58"]["trial"]
        for row, ref in zip(data["tracks"], old, strict=True):
            assert row["frame"] == ref["frame"] and row["observed"] == ref["future"]
            assert [row["x"], row["previous_y"]] == ref["trial"]
    before, after = data["previous"], data["trial"]
    checks = dict(coverage=data["readable"] >= 60 and data["changed_readable"] >= 10,
                  median=after["median"] <= before["median"] * .9,
                  tail=after["p90"] <= before["p90"] * 1.05, close=after["within_15"] >= before["within_15"])
    return dict(course=case, checks=checks, passed=all(checks.values()), **data)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=("d", "g", "h", "i", "j"))
    for arg in ("kit", "selected", "previous", "trial"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--cache", type=Path)
    args = cli.parse_args()
    if args.case in ("d", "g", "h") and not args.cache:
        cli.error("Provide a directory for the earlier recordings")
    print(json.dumps(report(**vars(args)), indent=2, allow_nan=False))
