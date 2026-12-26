"""Audit both running notebooks, the early rotations and final pictured scores."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from original import HERE, lines, read, replay, save, timeline
from audit import matching, print_cards, recording

ROLES = ("release", "trial")


def confirmed_turns(folder, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    from agent import component_boxes, game_thumbnail
    from hexagon import read_board, steering

    packets, frames = timeline(folder)
    turns = {t["frame"]: t for t in lines(folder / "turns.jsonl")}
    records = []
    last = None

    def board(frame):
        key = frames[frame]
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        stacks, incoming = read_board(game_thumbnail(raw, 256), component_boxes)
        (piece,) = incoming
        return stacks, piece

    def receipt(frame, tool):
        ack = turns[frame]["previous"]
        assert ack["ok"] is True and ack["tool"] == tool and ack["frame"] == frame
        assert frame - 4 < ack["run_frame"] <= ack["received_frame"] <= frame
        assert not any(ack.get(k) for k in ("notice", "dropped", "error", "replaced"))
        return ack["run_frame"]

    for packet in packets:
        frame = packet["frame"]
        turn = turns[frame]
        if turn["tool"] != "press_key":
            continue
        start, last = last, frame
        if start is None or frame - start != 8:
            continue
        key = turn["params"]["key"]
        assert key == turns[start]["params"]["key"] and key in (
            "ArrowLeft",
            "ArrowRight",
        )
        assert turns[start + 4]["tool"] == "skip"
        direction = 1 if key == "ArrowRight" else -1
        stacks, incoming = board(start)
        before, prior_piece = board(frame - 1)
        landed, piece = board(frame)
        assert all(stacks != stacks[i:] + stacks[:i] for i in range(1, 6))
        assert before == landed == stacks[-direction:] + stacks[:-direction]
        assert incoming[1:] == prior_piece[1:] == piece[1:]
        assert incoming[0] > piece[0] and prior_piece[0] >= piece[0]
        planned = steering(stacks, *incoming[1:])
        remaining = steering(landed, *piece[1:])
        assert (
            abs(planned) >= 2
            and remaining == planned - direction
            and remaining * direction > 0
        )
        records.append(
            dict(
                frame=frame,
                key=key,
                first_arrow_frame=start,
                first_arrow_ran=receipt(start + 4, "press_key"),
                skip_ran=receipt(frame, "skip"),
                second_arrow_ran=receipt(frame + 4, "press_key")
                if frame + 4 in turns
                else None,
                source_picture=frames[start],
                previous_picture=frames[frame - 1],
                current_picture=frames[frame],
                steps=[planned, remaining],
                gaps=[incoming[0], prior_piece[0], piece[0]],
                stacks=stacks,
                rotated=landed,
                incoming_lane=piece[1],
                incoming_color=piece[2],
            )
        )
    return records


def verify_player(folder, source, kit, role):
    result = replay(folder, source, kit, role, pins=read(HERE / "builds.json")[role])
    result["confirmed"] = (
        confirmed_turns(folder, source, kit) if role == "trial" else []
    )
    return result


def arrow_sequence(inputs):
    presses = {
        role: [
            (frame, params["key"])
            for frame, (tool, params) in turns.items()
            if tool == "press_key"
        ]
        for role, turns in inputs.items()
    }
    pairs = list(zip(presses["release"], presses["trial"]))
    first = next((i for i, (a, b) in enumerate(pairs) if a[1] != b[1]), len(pairs))
    same = first == len(presses["release"]) == len(presses["trial"])
    result = dict(
        counts={r: len(p) for r, p in presses.items()},
        common_direction_prefix=first,
        identical_directions=same,
    )
    if same:
        offsets = Counter(b[0] - a[0] for a, b in pairs)
        result["trial_minus_release_frames"] = {
            str(k): offsets[k] for k in sorted(offsets)
        }
    else:
        result["next_press"] = {
            r: (list(p[first]) if first < len(p) else None) for r, p in presses.items()
        }
    return result


def assess(root, release, trial, kit):
    ids = read(HERE / "builds.json")
    labels = read(HERE / "scores.json")
    courses = read(HERE / "courses.json")
    records = {}
    by_picture = set()
    for name, course in courses.items():
        dest = root / name / "evidence"
        assert not (dest / "repeat").exists()
        host = read(dest / "host.json")
        assert (host["system"], host["arch"], host["course"]) == (
            "Linux",
            "x86_64",
            name,
        )
        assert host["builds"] == ids and host["package"] == read(HERE / "package.json")
        assert (
            host["stage"]["verified_files"] == 102
            and host["stage"]["notebook"] == ids["release"]["notebook"]
        )
        results, inputs, pictures = {}, {}, {}
        for role, source in zip(ROLES, (release, trial), strict=True):
            folder = dest / "first" / role
            row, inputs[role], pictures[role] = recording(
                folder, course, ids[role], labels
            )
            replayed = json.loads(
                subprocess.check_output(
                    [sys.executable, __file__, "replay", folder, source, kit, role]
                )
            )
            assert (
                replayed["replies"] == row["decisions"]
                and replayed["pictures"] == row["delivered"]
            )
            row["acknowledgments"] = replayed["following_acknowledgments"]
            row["clean"] &= row["acknowledgments"] == row["decisions"] - 1
            row["early_turns"] = replayed["confirmed"]
            assert row["raw_score"] is None and row["written_score"] == 0
            results[role] = row
            by_picture.add(row["final_picture"])
        controls = matching(*inputs.values())
        cameras = matching(*pictures.values())
        first = controls["first_difference"]
        first_change = (
            None
            if first is None
            else dict(
                frame=first,
                same_picture=pictures["release"].get(first)
                == pictures["trial"].get(first),
                **{r: inputs[r].get(first) for r in ROLES},
            )
        )
        assert results["release"]["seed"] == results["trial"]["seed"]
        shared_opening = pictures["release"][1] == pictures["trial"][1]
        records[name] = dict(
            players=results,
            first_change=first_change,
            controls=controls,
            arrows=arrow_sequence(inputs),
            pictures=cameras,
            shared_opening=shared_opening,
            run=host["run"],
            opening=pictures["release"][1],
            order=course["order"],
        )
    assert by_picture == set(labels)
    fresh = [r for n, r in records.items() if courses[n]["group"] == "fresh"]
    assert len({r["players"]["release"]["seed"] for r in records.values()}) == len(
        courses
    )
    scores = [[r["players"][p]["score"]["value"] for r in fresh] for p in ROLES]
    readable = all(type(v) is int for role in scores for v in role)
    complete = all(
        r["shared_opening"]
        and all(p["clock"] and p["clean"] for p in r["players"].values())
        for r in records.values()
    )
    gains = [b - a for a, b in zip(*scores, strict=True)] if readable else []
    original = read(HERE / "original.json")
    return dict(
        boards=records,
        complete=complete,
        original_seconds_gained=original["seconds_gained"],
        timing_pass=original["seconds_gained"] >= 0.2,
        fresh_totals={
            p: sum(row) if readable else None for p, row in zip(ROLES, scores)
        },
        fresh_wins=sum(v > 0 for v in gains),
        fresh_losses=sum(v < 0 for v in gains),
        gameplay_pass=complete
        and readable
        and sum(v > 0 for v in gains) >= 2
        and min(gains) >= 0
        and sum(gains) > 0,
    )


if __name__ == "__main__":
    if sys.argv[1] == "replay":
        print(json.dumps(verify_player(*map(Path, sys.argv[2:5]), sys.argv[5])))
    elif sys.argv[1] == "cards":
        print_cards(Path(sys.argv[2]), Path(sys.argv[3]), read(HERE / "courses.json"))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("root", "release", "trial", "kit"):
            parser.add_argument(name, type=Path)
        parser.add_argument("--check", action="store_true")
        args = parser.parse_args()
        data = assess(args.root, args.release, args.trial, args.kit)
        if args.check:
            assert data == read(HERE / "results.json")
        else:
            save(HERE / "results.json", data)
        for name, board in data["boards"].items():
            print(
                name,
                [board["players"][r]["score"]["value"] for r in ROLES],
                len(board["players"]["trial"]["early_turns"]),
                board["first_change"],
            )
        print(data["fresh_totals"], data["timing_pass"], data["gameplay_pass"])
