"""Recount each photographed round, locate the first different answer and compare clocks."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sequences"))
from score import clicked_color, inspect_image, intervals, read, score

sys.path.remove(str(HERE.parent / "sequences"))


def unfinished_round(path, result, camera, labels):
    peak = result["pictured_peak"]
    since = result["first_seen_s"][str(peak)]
    accepted = [c for c in result["accepted_clicks"] if c["applied_s"] > since]
    final = json.loads((path / "turns.jsonl").read_bytes().splitlines()[-1])
    pending = None
    if final["tool"] == "click":
        pending = clicked_color(
            path / "pictures" / (final["image_sha256"] + ".jpg"), final["params"]
        )
    assert result["requested_clicks"] == len(result["accepted_clicks"]) + int(
        pending is not None
    )
    colors = [c["color"] for c in accepted] + ([pending] if pending else [])
    if not colors:
        return dict(accepted=[], final_request_without_receipt=None)
    stop = accepted[0]["requested_s"] if accepted else final["seconds"]
    lamps = {}
    watched = []
    for t, key in camera:
        if since <= t <= stop:
            if key not in lamps:
                lamps[key] = inspect_image(path / "pictures" / (key + ".jpg"), labels)[
                    1
                ]
            watched.append((t, lamps[key]))
    blocks = intervals(watched)
    first_dark = next(i for i, b in enumerate(blocks) if b["color"] == "none")
    cues = [b for b in blocks[first_dark:] if b["color"] != "none"]
    assert all(b["end"] > b["start"] and "+" not in b["color"] for b in cues)
    assert len(cues) == peak + 1 and colors == [b["color"] for b in cues[: len(colors)]]
    return dict(
        cues=[b["color"] for b in cues],
        accepted=[c["color"] for c in accepted],
        final_request_without_receipt=pending,
    )


def first_difference(folder, feeds):
    def turns(role):
        path = folder / role / "turns.jsonl"
        return [json.loads(line) for line in path.read_bytes().splitlines()]

    old, new = turns("release"), turns("trial")
    assert len(old) == len(new) == 299
    for a, b in zip(old, new, strict=True):
        assert a["frame"] == b["frame"]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            frame = a["frame"]
            # Check every original organizer picture, including the current decision.
            same = feeds["release"][:frame] == feeds["trial"][:frame]
            changed = next(
                (
                    round(20 * x[0])
                    for x, y in zip(feeds["release"], feeds["trial"], strict=True)
                    if x != y
                ),
                None,
            )
            return dict(
                frame=frame,
                seconds=a["seconds"],
                release=[a["tool"], a["params"]],
                trial=[b["tool"], b["params"]],
                same_pictures_through_decision=same,
                first_different_picture_frame=changed,
            )
    return None


def compare(root, case, labels, builds, cases):
    folder = root / case
    schedule = read(folder / "schedule.json")
    assert len(schedule) == 2 and schedule[0]["role"] == cases[case]["first"]
    assert (
        schedule[0]["start_ns"]
        < schedule[0]["end_ns"]
        <= schedule[1]["start_ns"]
        < schedule[1]["end_ns"]
    )
    sides, feeds = {}, {}
    for role in ("release", "trial"):
        path = folder / role
        meta = read(path / "practice.json")
        assert (meta["practice_date"], meta["practice_seed_salt"]) == (
            cases[case]["day"],
            cases[case]["salt"],
        )
        listening = read(path / "notebook/listening.json")
        assert listening["notebook_sha256"] == builds[role]["notebook"]
        result, feeds[role] = score(path, labels, builds[role]["notebook"], seconds=60)
        sides[role] = result
        assert result["clean"] and result["turns"] == 299 and result["pictures"] == 1196
        assert result["unread"] == 0 and result["pictured_peak"] == len(
            result["rounds"]
        )
        assert all(r["matches"] for r in result["rounds"])
        result["unfinished_round"] = unfinished_round(path, result, feeds[role], labels)
    old, new = sides["release"], sides["trial"]
    assert old["seed"] == new["seed"]
    separation = first_difference(folder, feeds)
    if separation:
        assert separation["same_pictures_through_decision"]
    old_seven, new_seven = (side["first_seen_s"].get("7") for side in (old, new))
    return dict(
        seed=old["seed"],
        first_different_reply=separation,
        release=old,
        trial=new,
        round_gain=new["pictured_peak"] - old["pictured_peak"],
        seconds_saved_to_seven=round(old_seven - new_seven, 2)
        if None not in (old_seven, new_seven)
        else None,
    )


def measure(root):
    cases, builds = read(HERE / "cases.json"), read(HERE / "builds.json")
    labels = read(HERE / "digits.json")
    games = {case: compare(root, case, labels, builds, cases) for case in cases}
    fresh = [games[case] for case in ("e", "f")]
    assert len({g["seed"] for g in games.values()}) == len(games)
    qualified = all(
        g["seconds_saved_to_seven"] is not None
        and g["seconds_saved_to_seven"] >= 1
        and g["round_gain"] >= 0
        for g in fresh
    ) and any(g["round_gain"] > 0 for g in fresh)
    return dict(games=games, registered_game_comparison_passed=qualified)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = measure(args.games)
    if args.write:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "results.json")
    for name, g in result["games"].items():
        print(
            name,
            g["release"]["pictured_peak"],
            g["trial"]["pictured_peak"],
            g["seconds_saved_to_seven"],
        )
    print("Registered comparison:", result["registered_game_comparison_passed"])
