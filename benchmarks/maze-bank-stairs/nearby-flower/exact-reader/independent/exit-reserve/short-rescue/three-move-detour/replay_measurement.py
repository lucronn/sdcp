"""Check the native replay transcripts against the original optical records and controls."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
LIVE = run_path(str(HERE / "check.py"))
TOOLS = run_path(str(HERE.parent / "qualification/partial-readings/measure.py"))
OPENINGS = run_path(str(HERE / "cross_replay.py"))["OPENINGS"]


def verify(rows, report, eligible, available):
    count = report["matching_turns"]
    assert 0 <= count <= len(rows) and report["requested_frame"] == max(rows)
    assert report["controls_sha256"] == TOOLS["transcript"](rows, count)
    status = report["status"]
    if status == "matched":
        assert count == len(rows)
        last = max(rows)
    else:
        last = report["frame"]
        assert last == (count + 1) * 4
        row = rows[last]
        if status == "unavailable_scene":
            assert report["image"] == row["image_sha256"] and report["image"] not in available
            assert row["maze_tiles"] is None or row.get("hud") is None
            assert last not in eligible
        else:
            assert status == "different_action"
            assert report["replayed"] != report["recorded"] == [row["tool"], row["params"]]
    assert report["partial_readings_used"] == sum(frame <= last for frame in eligible)
    return count


def measure():
    ids = json.loads((HERE / "identity.json").read_bytes())
    notebooks = dict(candidate=ids["candidate"], candidate_agent=ids["agent_sha256"])
    reports = json.loads((HERE / "native-game-replays.json").read_bytes())
    results = {}
    for board, pictures in OPENINGS.items():
        slot = "three-move-detour-" + board
        date = LIVE["BOARDS"][board][0]
        summary, rows, files, job = LIVE["read"](slot, "candidate", date, HERE, notebooks)
        native = reports[slot]
        assert native["recorded_notebook"] == native["tested"]["notebook"] == job["notebook"]
        opening = TOOLS["openings"](rows)
        TOOLS["verify_opening_images"](pictures, set(opening.values()))
        available = set(opening.values()) | {sha256(data).hexdigest() for name, data in files.items()
                                             if Path(name).name == name and name.endswith(".jpg")}
        partials = {frame for frame, row in rows.items() if "maze_scene" in row}
        assert all((frame in partials) == (frame not in opening and (row["maze_tiles"] is None or row.get("hud") is None))
                   for frame, row in rows.items())
        for frame in partials:
            scene = rows[frame]["maze_scene"]
            assert len(scene["cells"]) == 600 and isinstance(scene["hud"], dict)
        count = verify(rows, native["tested"], partials, available)
        raw_bytes = sum(row["image_bytes"] for row in rows.values())
        opening_bytes = sum(rows[frame]["image_bytes"] for frame in opening)
        assert native["tested"]["jpeg_input_turns"] == len(opening)
        assert native["tested"]["jpeg_input_bytes"] == opening_bytes
        result = dict(pictured_peak=summary["peak"]["score"], delivered=len(rows), replayed=count,
                      opening_turns=len(opening), distinct_opening_jpegs=len(set(opening.values())),
                      live_jpeg_bytes=raw_bytes, native_replay_jpeg_bytes=opening_bytes,
                      complete_board_turns=len(rows) - len(opening) - len(partials), partial_turns=len(partials))
        if "without_partial" in native:
            control = native["without_partial"]
            assert control["notebook"] == job["notebook"]
            result["replayed_without_partial"] = verify(rows, control, set(), available)
        results[board] = result
    return results


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
