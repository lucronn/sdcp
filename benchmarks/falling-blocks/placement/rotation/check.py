"""Recheck four games, compare the first different decision, and trace the original bar."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import contents, history, pictured_outcomes
from measure import count_pile
from measure_trail import measure_run
from rotations import clockwise, poses, rotation_counts, sequence


def game(setting, role, archive, identity, seconds, *, validate_controls=None):
    files = contents(archive)
    receipts = json.loads(files["practice.json"])
    served = json.loads(files["served.json"])
    module = "previous_module" if role == "previous" else "candidate_module"
    assert (
        served["agent"] == identity["agent"]
        and served["falling_blocks"] == identity[module]
    )
    info = setting["info"]
    assert all(
        sha256(jpg).hexdigest() == Path(name).stem
        for name, jpg in files.items()
        if name.startswith("pictures/")
    )
    r = measure_run(
        files,
        identity["previous" if role == "previous" else "candidate"],
        setting["id"],
        info["viewport"],
        setting["day"],
        seconds,
        info["description"],
        info["controls"],
        validate_controls is None,
        picture_counter=count_pile,
    )
    witnesses, ending_pile = pictured_outcomes(
        files, info["viewport"], r["clears"], r["terminal"]
    )
    turn_rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    if validate_controls is not None:
        for turn in turn_rows:
            validate_controls(turn)
    turns = {turn["frame"]: turn for turn in turn_rows}
    timeline = history(files)
    seen = poses(files, timeline, info["viewport"])
    verified = [w for w in witnesses if w["verified"]]
    controls_clean = (
        r["turns"] == r["scheduled"]
        and not r["replaced"]
        and all(receipts[key] == 0 for key in ("dropped", "refused", "agent_errors"))
    )
    summary = dict(
        notebook=served["notebook"],
        archive_sha256=sha256(archive.read_bytes()).hexdigest(),
        seed=r["seed"],
        opening=r["opening"],
        game_seconds=receipts["game_s"],
        scheduled=r["scheduled"],
        replies=r["turns"],
        replaced=r["replaced"],
        dropped=receipts["dropped"],
        refused=receipts["refused"],
        agent_errors=receipts["agent_errors"],
        raw_score=receipts["raw_score"],
        control_delivery_passed=controls_clean,
        rows=sum(len(w["rows"]) for w in verified),
        pictured_rows=r["pictured_row_clears"],
        placement_lower_bound=r["area_lower_bound"],
        ending_pile=ending_pile,
        movement=rotation_counts(turns, seen),
        game_over=r["terminal"],
        clears=[
            dict(frame=w["frame"], rows=w["rows"], before=w["before"], after=w["after"])
            for w in verified
        ],
        unresolved_clears=[w for w in witnesses if not w["verified"]],
    )
    return summary, (turns, timeline, seen)


def first_change(old, new):
    old_turns, old_timeline, old_poses = old
    new_turns, new_timeline, new_poses = new
    common = 0
    for frame in sorted(old_turns.keys() | new_turns.keys()):
        a, b = old_turns.get(frame), new_turns.get(frame)
        equal_pictures = all(
            t in old_timeline and old_timeline[t] == new_timeline.get(t)
            for t in range(frame - 3, frame + 1)
        )
        if (
            not a
            or not b
            or not equal_pictures
            or (a["tool"], a["params"]) != (b["tool"], b["params"])
        ):
            return dict(
                common_decisions=common,
                frame=frame,
                same_current_pictures=equal_pictures,
                previous=sequence(
                    old_turns, old_timeline, old_poses, frame - 4, frame + 8
                ),
                rotation=sequence(
                    new_turns, new_timeline, new_poses, frame - 4, frame + 8
                ),
            )
        common += 1
    return dict(common_decisions=common, frame=None)


def original_bar(data):
    turns, timeline, seen = data
    start, end = 8212, 8224
    records = sequence(turns, timeline, seen, start, end)
    a, b = seen[start], seen[start + 4]
    assert (
        a.shape == b.shape == ((0, 0), (0, 1), (0, 2), (0, 3))
        and b.top == a.top + 1
        and a.left == b.left
    )
    assert turns[start]["key"] == turns[start + 4]["key"] == "ArrowUp"
    assert (
        turns[start + 4]["previous"]["run_frame"] == start + 1
        and turns[start + 8]["previous"]["run_frame"] == start + 5
    )
    assert all(seen[t].pile == a.pile for t in range(start, end + 1))
    assert [seen[t].shape for t in range(start, end + 1)] == [a.shape] * 5 + [
        clockwise(a.shape)
    ] * 4 + [a.shape] * 4
    return records


def check(folder=HERE):
    protocol = json.loads((folder / "protocol.json").read_text())
    identity = json.loads((folder / "identity.json").read_text())
    games, forks = {}, {}
    for name, setting in protocol["settings"].items():
        pair, details = {}, {}
        for role in ("previous", "rotation"):
            archive = (
                folder.parent / "endurance/trial-long.tar.xz"
                if (name, role) == ("repeat", "previous")
                else folder / f"{name}-{role}.tar.xz"
            )
            pair[role], details[role] = game(
                setting, role, archive, identity, protocol["seconds"]
            )
        old, new = pair["previous"], pair["rotation"]
        assert old["seed"] == new["seed"] and old["opening"] == new["opening"]
        if name == "repeat":
            bar = original_bar(details["previous"])
            assert old["rows"] == 17
        games[name] = pair
        forks[name] = first_change(details["previous"], details["rotation"])
    assert games["repeat"]["previous"]["seed"] != games["fresh"]["previous"]["seed"]

    def survival_frame(game):
        if game["game_over"]:
            return game["game_over"]["frame"]
        return protocol["seconds"] * 20

    checks = dict(
        repeat_twenty=games["repeat"]["rotation"]["rows"]
        >= protocol["minimum_repeat_rows"]
    )
    for name, pair in games.items():
        old, new = pair["previous"], pair["rotation"]
        checks[name + "_rows"] = (
            new["rows"] >= old["pictured_rows"] and not new["unresolved_clears"]
        )
        checks[name + "_survival"] = survival_frame(new) >= survival_frame(old)
        checks[name + "_delivery"] = new["control_delivery_passed"]
    return dict(
        games=games,
        first_different_decisions=forks,
        original_bar=bar,
        criteria=checks,
        gameplay_passed=all(checks.values()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=HERE)
    print(json.dumps(check(parser.parse_args().directory), indent=2))
