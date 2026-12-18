"""Verify the scored runs, their control receipts, the frame grids and both pickup sorts."""

import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from zlib import crc32

from course_pictures import inspect
from optics import observations, solid_pixels

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "racing-reserve"))
from check import generated, lines, ordinary, read
from road_pixels import compact_boxes, race_colors, track_image, track_player

COURSES = {"a": "2026-10-27", "b": "2026-10-28"}
MODES = ("parent", "candidate")


def track_witness(left, right):
    """Look for two different incoming objects before the cars have made different moves."""
    folders = (left, right)
    runs = [
        {r["frame"]: r for r in lines(folder / "turns.jsonl.gz")} for folder in folders
    ]
    compared = 0
    through = None
    for frame in range(4, 241, 4):
        if any(frame not in run for run in runs):
            break
        rows = [run[frame] for run in runs]
        if rows[0]["race_screen"] != rows[1]["race_screen"]:
            break
        if rows[0]["race_screen"] == "racing":
            compared += 1
            through = frame
        if (
            rows[0]["race_screen"] == "racing"
            and rows[0]["image_sha256"] != rows[1]["image_sha256"]
        ):
            shapes = []
            for folder, row in zip(folders, rows):
                data = (folder / "opening" / f"{frame:05d}.jpg").read_bytes()
                assert sha256(data).hexdigest() == row["image_sha256"]
                colors = race_colors(track_image(data))
                incoming = {}
                for name, mask in (
                    ("hazards", colors.hazards),
                    ("pickups", colors.pickups),
                ):
                    strip = mask.crop((0, 0, 256, 128))
                    strip.paste(0, (0, 0, 80, 26))
                    incoming[name] = [
                        b
                        for b in compact_boxes(strip)
                        if b[0] >= 2
                        and b[1] >= 2
                        and b[2] < 254
                        and b[3] < 126
                        and min(b[2] - b[0], b[3] - b[1]) >= 6
                        and strip.crop(b).histogram()[255]
                        >= 0.82 * (b[2] - b[0]) * (b[3] - b[1])
                    ]
                shapes.append(incoming)
            if shapes[0] != shapes[1]:
                return dict(
                    frames_compared=compared,
                    through=through,
                    different_incoming_body=True,
                    pictures=[row["image_sha256"] for row in rows],
                    sources=shapes,
                )
        if (rows[0]["tool"], rows[0]["params"]) != (rows[1]["tool"], rows[1]["params"]):
            break
    return dict(
        frames_compared=compared, through=through, different_incoming_body=False
    )


def first_difference(left, right):
    common = sorted(left.keys() & right.keys())
    same_pictures = True
    same_grid = True
    for frame in sorted(left.keys() | right.keys()):
        if frame not in left or frame not in right:
            same_grid = False
            continue
        a, b = left[frame], right[frame]
        same_pictures &= a["image_sha256"] == b["image_sha256"]
        if (a["tool"], a["params"]) == (b["tool"], b["params"]):
            continue
        record = dict(
            frame=frame,
            same_picture=a["image_sha256"] == b["image_sha256"],
            identical_picture_prefix=same_pictures and same_grid,
        )
        for name, turns in (("parent", left), ("candidate", right)):
            this = turns[frame]
            following = next((turns[f] for f in sorted(turns) if f > frame), None)
            receipt = following["previous"] if following else None
            if receipt:
                assert receipt["tool"] == this["tool"] and receipt["ok"]
                assert (
                    frame
                    <= receipt["run_frame"]
                    <= receipt["received_frame"]
                    <= receipt["frame"]
                )
            record[name] = dict(
                tool=this["tool"],
                params=this["params"],
                photo=this["image_sha256"],
                score=this["race_score"],
                ran_at_arrival=receipt["run_frame"] if receipt else None,
                applied=receipt["frame"] if receipt else None,
            )
        return record
    assert common
    return None


def pair(name, ids):
    folder = HERE / "races" / name
    expected_seed = (
        crc32(f"sdcp-pickups-{name}-20261218:off_line".encode()) & 0xFFFFFFFF
    )
    result = {}
    turns = {}
    for mode in MODES:
        outcome, rows = ordinary(mode, ids, folder, practice_date=COURSES[name])
        assert outcome["seed"] == expected_seed
        turns[mode] = {r["frame"]: r for r in rows}
        timing = lines(folder / mode / "decision-timings.jsonl.gz")
        outcome["median_decision_cpu_ms"] = round(
            median(r["agent_thread_cpu_ns"] for r in timing) / 1e6, 3
        )
        outcome["unchanged_score_after_menu"] = sum(
            a["race_screen"] == b["race_screen"] == "racing"
            and a["race_score"] is not None
            and a["race_score"] == b["race_score"]
            for a, b in zip(rows, rows[1:])
        )
        result[mode] = outcome
    a, b = (result[k] for k in MODES)
    assert a["layout"] == b["layout"]
    common = turns["parent"].keys() & turns["candidate"].keys()
    same_moves = sum(
        (turns["parent"][f]["tool"], turns["parent"][f]["params"])
        == (turns["candidate"][f]["tool"], turns["candidate"][f]["params"])
        for f in common
    )
    return dict(
        date=COURSES[name],
        seed=expected_seed,
        **result,
        common_decisions=len(common),
        same_moves=same_moves,
        same_pictures=sum(
            turns["parent"][f]["image_sha256"] == turns["candidate"][f]["image_sha256"]
            for f in common
        ),
        first_different_move=first_difference(turns["parent"], turns["candidate"]),
    )


def suite_results(ids):
    numbers = {}
    for name, file in (
        ("mac", "mac-suite.log"),
        ("linux", "linux-suite.log"),
        ("mac_controls", "controls.log"),
        ("linux_controls", "linux-controls.log"),
    ):
        file = HERE / file
        text = file.read_text()
        assert text.rstrip().endswith("OK")
        if name in ("mac", "linux"):
            assert (
                text.splitlines()[0]
                == f"Tested candidate {ids['candidate']} agent {ids['candidate_agent']}"
            )
        numbers[name] = int(
            re.search(r"^Ran (\d+) tests? in ", text, re.MULTILINE).group(1)
        )
    return numbers


def recovered_opening(pair_result):
    folder = HERE / "matched-inputs"
    packets = read(folder / "packets.json")
    runs = {
        name: {r["frame"]: r for r in lines(HERE / "races/a" / name / "turns.jsonl.gz")}
        for name in MODES
    }
    opening = HERE / "races/a/parent/opening"
    photos = {sha256(p.read_bytes()).hexdigest(): p for p in opening.glob("*.jpg")}
    for photo in (folder / "strips").glob("*.jpg"):
        assert sha256(photo.read_bytes()).hexdigest() == photo.stem
        photos[photo.stem] = photo
    first = pair_result["first_different_move"]
    assert first["identical_picture_prefix"]
    assert [p["frame"] for p in packets] == list(range(4, first["frame"] + 1, 4))
    for packet in packets:
        f = packet["frame"]
        assert (
            packet["image"]
            == runs["parent"][f]["image_sha256"]
            == runs["candidate"][f]["image_sha256"]
        )
        assert packet["elapsed_s"] == f / 20 and packet["image"] in photos
        assert all(
            h in photos and t <= packet["elapsed_s"] for t, h in packet["frames"]
        )
        for key in ("tool", "ok", "frame", "error", "dropped"):
            assert packet["last_action"].get(key) == runs["parent"][f]["previous"].get(
                key
            )
    replays = {m: read(folder / (m + ".json")) for m in MODES}
    for mode, row in replays.items():
        assert (
            row["mode"] == mode
            and row["decisions"] == len(packets)
            and row["through"] == first["frame"]
        )
        assert row["last_picture"] == first[mode]["photo"]
    reversal = replays["candidate"]
    for field, mode in (("action", "candidate"), ("restored", "parent")):
        assert reversal[field] == [first[mode]["tool"], first[mode]["params"]]
    pic = race_colors(track_image(photos[packets[-1]["image"]].read_bytes()))
    x, y, _ = track_player(pic.car, pic.filled)
    raw = pic.pickups.copy()
    raw.paste(0, (x - 8, y - 8, x + 9, y + 9))
    box = tuple(reversal["region"])
    assert raw.crop(box).histogram()[255] == reversal["blue"]
    assert solid_pixels(raw).crop(box).histogram()[255] == reversal["supported"]
    return replays


def report():
    ids = read(HERE / "identity.json")
    assert sha256((HERE / "pickups.patch").read_bytes()).hexdigest() == ids["patch"]
    assert observations() == read(HERE / "optics.json")
    cases = json.loads(json.dumps(inspect()))
    assert cases == read(HERE / "course-pictures.json")
    trials = {c: pair(c, ids) for c in COURSES}
    chronological = [
        read(HERE / "races" / c / m / "entrant.json")
        for c, m in (
            ("a", "parent"),
            ("a", "candidate"),
            ("b", "candidate"),
            ("b", "parent"),
        )
    ]
    assert all(r["ready_ns"] < r["end_ns"] for r in chronological)
    assert all(
        a["end_ns"] < b["ready_ns"] for a, b in zip(chronological, chronological[1:])
    )
    clean = generated(ids, HERE / "course-runs", first_seed=68023, seed_step=1811)
    total = {
        mode: sum(course[mode]["points"] for course in trials.values())
        for mode in MODES
    }
    witness = {
        mode: track_witness(HERE / "races/a" / mode, HERE / "races/b" / mode)
        for mode in MODES
    }
    distinct = any(r["different_incoming_body"] for r in witness.values())
    eligible = (
        distinct
        and total["candidate"] > total["parent"]
        and all(
            course["candidate"]["points"] >= course["parent"]["points"]
            and course["candidate"]["race_endings"] <= course["parent"]["race_endings"]
            and all(
                course[n]["errors"] == 0 and course[n]["wall_capped"] is None
                for n in MODES
            )
            for course in trials.values()
        )
        and clean["totals"]["trial"]["points"] >= clean["totals"]["base"]["points"]
        and all(
            not row["base"]["finished"] or row["trial"]["finished"]
            for row in clean["courses"]
        )
    )
    registrations = read(HERE / "registries.json")
    for host in ("mac", "linux"):
        entry = registrations[host]
        assert entry["notebook"] == ids["parent"]
        assert entry["selected_modules"]["agent.py"] == ids["parent_agent"]
        assert entry["target"] == f"by-sha256/{ids['parent']}.ipynb"
    assert not eligible
    return dict(
        candidate=ids["candidate"],
        tests=suite_results(ids),
        organizer=trials,
        matched_opening=recovered_opening(trials["a"]),
        total_points=total,
        distinct_tracks_verified=distinct,
        track_witness=witness,
        changed_course_openings=[r["seed"] for r in cases],
        selected={host: r["notebook"] for host, r in registrations.items()},
        generated=clean,
        qualifies_for_four_games=eligible,
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
