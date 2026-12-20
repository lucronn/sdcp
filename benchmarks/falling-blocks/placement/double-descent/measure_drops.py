"""Recount rows in the first practice games and trace the first changed input."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROTATION = HERE.parent / "rotation"
sys.path.insert(0, str(ROTATION))
from check import game
from check_games import contents
from fork import DOUBLE, KEYS
from measure import board
from rotations import Pose, contiguous, normalized

HELD_DOUBLE = (
    "sequence",
    {"steps": [{"keys": [], "duration_frames": 1}] + DOUBLE[1]["steps"]},
)


def validate_turn(turn):
    action = (turn["tool"], turn["params"])
    assert action in [
        ("skip", {}),
        *(("press_key", {"key": k}) for k in KEYS),
        DOUBLE,
        HELD_DOUBLE,
    ]


def record(folder, host, version, role):
    day = {"mac": 26, "linux": 27 if version == "initial" else 28}[host]
    identity = json.loads((folder / "identity.json").read_bytes())
    setting = json.loads((ROTATION / "protocol.json").read_bytes())["settings"]["fresh"]
    setting["day"] = f"2026-12-{day}"
    root = HERE / "initial" if host == "mac" and role == "previous" else folder
    if host == "linux" and (
        version == "release-first"
        or (version in ("confirmed", "reacquire") and role == "previous")
    ):
        root = HERE / "unseen"
    archive = root / f"{host}-{role}.tar.xz"
    summary, data = game(
        setting, role, archive, identity, 180, validate_controls=validate_turn
    )
    # The recording may begin with a piece already in the air. The ordinary
    # pile reader waits for a spawn at row zero. For this opening only, read
    # the four cells directly while the rest of the pictured board is empty.
    _, timeline, poses = data
    files = contents(archive)
    cache = {}
    for tick in sorted(timeline):
        if tick in poses:
            break
        key = timeline[tick]
        if key not in cache:
            cache[key] = board(
                files["pictures/" + key + ".jpg"], setting["info"]["viewport"]
            )
        cells, banner = cache[key]
        if banner or len(cells) > 4 or any(row == 19 for row, _ in cells):
            break
        if len(cells) == 4 and contiguous(cells):
            poses[tick] = Pose(
                normalized(cells),
                min(col for _, col in cells),
                min(row for row, _ in cells),
                frozenset(),
            )
    assert summary["seed"] == (
        2486837965
        if host == "linux" and version in ("confirmed", "release-first", "reacquire")
        else 1417771198
    )
    turns = data[0]
    sequences = [t["frame"] for t in turns.values() if t["tool"] == "sequence"]
    return dict(day=setting["day"], sequences=len(sequences), **summary), data


def compare(old, new):
    a, old_images, old_poses = old
    b, new_images, new_poses = new

    def action(turn):
        return (turn["tool"], turn["params"])

    common_frames = sorted(a.keys() & b.keys())
    same_controls = sum(action(a[t]) == action(b[t]) for t in common_frames)
    different = next((t for t in common_frames if action(a[t]) != action(b[t])), None)
    info = dict(
        first_change=different,
        same_controls=same_controls,
        shared_decision_frames=len(common_frames),
        same_decision_pictures=sum(
            old_images[t] == new_images[t] for t in common_frames
        ),
        same_dense_pictures=sum(old_images[t] == new_images.get(t) for t in old_images),
        prior_pictures_identical=None,
        both_taps_seen=False,
    )
    if different is None:
        return info
    frame = different
    same_before = all(
        old_images.get(t) == new_images.get(t) for t in range(1, frame + 1)
    )
    info["prior_pictures_identical"] = same_before
    if not (
        same_before
        and frame in old_poses
        and frame in new_poses
        and a[frame]["key"] == "ArrowDown"
        and action(b[frame]) in (DOUBLE, HELD_DOUBLE)
    ):
        return info
    rows = []
    for t in range(frame - 4, frame + 9):
        row = {"frame": t}
        for name, images, poses in (
            ("previous", old_images, old_poses),
            ("candidate", new_images, new_poses),
        ):
            pose = poses.get(t)
            row[name] = dict(picture=images.get(t), top=pose.top if pose else None)
        rows.append(row)
    info.update(
        pictures=rows, previous=a[frame]["params"], candidate=b[frame]["params"]
    )
    receipts = []
    for turns in (a, b):
        if frame + 4 not in turns or frame + 8 not in turns:
            return info
        receipt = turns[frame + 4]["previous"]
        next_reply = turns[frame + 8]["previous"]
        if not (
            receipt.get("ok")
            and receipt.get("tool") == turns[frame]["tool"]
            and not any(
                receipt.get(k) for k in ("error", "replaced", "dropped", "notice")
            )
            and frame < receipt["run_frame"] <= receipt["received_frame"] <= frame + 4
            and receipt["frame"] == frame + 4
            and next_reply["frame"] == frame + 8
        ):
            return info
        receipts.append((receipt["frame"], next_reply["frame"]))
    start, end = receipts[0]
    # At each grid the canvas has already been drawn before its new reply
    # applies. The later grid picture is still evidence of the earlier reply.
    if old_images.get(start) != new_images.get(start) or start not in old_poses:
        return info
    ticks = list(range(start, end + 1))
    initial = old_poses[start]
    for track in (old_poses, new_poses):
        if any(
            t not in track
            or (track[t].shape, track[t].left, track[t].pile)
            != (initial.shape, initial.left, initial.pile)
            for t in ticks
        ):
            return info

    def falls(poses):
        return [
            (t, poses[t].top - poses[t - 1].top)
            for t in ticks[1:]
            if poses[t].top != poses[t - 1].top
        ]

    prev, trial = falls(old_poses), falls(new_poses)
    info.update(
        previous_changes=prev,
        candidate_changes=trial,
        receipt_frames=receipts,
        measured_through=end,
        fixed_column=initial.left,
    )
    info["both_taps_seen"] = (
        receipts[0][0] == receipts[1][0]
        and len(prev) == 1
        and len(trial) == 2
        and all(delta == 1 for _, delta in prev + trial)
        and all(t >= receipts[1][0] for t, _ in trial)
    )
    return info


def measure(version):
    folder = (
        HERE / version if version in ("initial", "confirmed", "reacquire") else HERE
    )
    games, forks, criteria = {}, {}, {}
    total_old = total_new = 0
    recovery = None
    for host in ("mac", "linux"):
        before, a = record(folder, host, version, "previous")
        after, b = record(folder, host, version, "candidate")
        assert before["seed"] == after["seed"] and before["opening"] == after["opening"]
        games[host] = {"previous": before, "candidate": after}
        forks[host] = compare(a, b)
        if version == "reacquire" and host == "mac":
            from verify_recovery import verify

            recovery = verify(HERE)
            criteria["pictured_stall_recovered"] = recovery["confirmed"]
        criteria[host + "_complete_rows"] = all(
            g["rows"] == g["pictured_rows"] and not g["unresolved_clears"]
            for g in (before, after)
        )
        criteria[host + "_more_rows"] = after["rows"] > before["rows"]
        criteria[host + "_delivery"] = all(
            g["scheduled"] == g["replies"] == 899 and g["control_delivery_passed"]
            for g in (before, after)
        )

        def end(g):
            return g["game_over"]["frame"] if g["game_over"] else 3600

        criteria[host + "_survival"] = end(after) >= end(before)
        total_old += before["rows"]
        total_new += after["rows"]
    criteria["independent_seeds"] = (
        games["mac"]["previous"]["seed"] != games["linux"]["previous"]["seed"]
    )
    criteria["aggregate_gain"] = total_new * 100 >= total_old * 115
    criteria["witness"] = any(f["both_taps_seen"] for f in forks.values())
    return dict(
        games=games,
        forks=forks,
        **({"stall_recovery": recovery} if recovery else {}),
        previous_total=total_old,
        candidate_total=total_new,
        criteria=criteria,
        gameplay_passed=all(criteria.values()),
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument(
        "version",
        choices=("initial", "repeat", "release-first", "confirmed", "reacquire"),
    )
    print(json.dumps(measure(arg.parse_args().version), indent=2))
