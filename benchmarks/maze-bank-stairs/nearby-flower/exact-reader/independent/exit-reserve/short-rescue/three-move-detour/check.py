"""Verify one dated first attempt against both previous games and its registered score threshold."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
QUAL = HERE.parent / "qualification"
CHECK = run_path(str(QUAL / "check.py"))
PAIR, POINTS = CHECK["PAIR"], CHECK["POINTS"]
BOARDS = run_path(str(HERE / "play.py"))["BOARDS"]


def read(slot, role, day, folder, ids):
    run = PAIR["maze_run"](slot, role, day, folder=folder, identities=ids, allow_first_floor_pair=True)
    CHECK["audit_game"](run)
    return run


def first_food(rows, frame):
    start = rows[frame]
    if start.get("hud") is None:
        return None
    steps = 0
    previous = start
    for now in list(rows.values()):
        if now["frame"] <= frame:
            continue
        if now["frame"] != previous["frame"] + 4 or not POINTS["receipt"](now, previous):
            break
        steps += int(previous["tool"] == "press_key")
        hud = now.get("hud")
        if hud is None or hud["battery"] <= 0 or hud["floor"] != start["hud"]["floor"]:
            break
        if hud["nutrients"] > start["hud"]["nutrients"]:
            return dict(frame=now["frame"], seconds=round(now["seconds"] - start["seconds"], 1),
                        acknowledged_keypresses=steps, before=start["hud"]["nutrients"], after=hud["nutrients"])
        previous = now
    return None


def compare(ref, new):
    old_score, left, _, prior = ref
    new_score, right, pictures, latest = new
    assert old_score["full_and_clean"] and old_score["game_seconds"] == 600
    assert prior["end_ns"] < latest["start_ns"]
    assert old_score["seed"] == new_score["seed"] and old_score["opening_walls_sha256"] == new_score["opening_walls_sha256"]
    changes = PAIR["forks"](left, right)
    fork = changes["first_changed_reply_on_shared_picture"]
    if fork:
        f = fork["frame"]
        image = pictures[f"fork-{f}.jpg"]
        assert sha256(image).hexdigest() == left[f]["image_sha256"] == right[f]["image_sha256"]
        cells, hud = POINTS["read_picture"](BytesIO(image))
        assert cells == left[f]["maze_tiles"] == right[f]["maze_tiles"] and hud == left[f]["hud"] == right[f]["hud"]
        for rows in (left, right):
            assert POINTS["receipt"](rows[f + 4], rows[f])
        fork.update(jpeg_sha256=sha256(image).hexdigest(),
                    reference_food_before_exit=first_food(left, f), trial_food_before_exit=first_food(right, f))
    prefix = sorted(right)[:changes["identical_prefix"]]
    return dict(reference_peak=old_score["peak"]["score"], reference_first_life=old_score["first_life_peak"]["score"],
                difference=new_score["peak"]["score"] - old_score["peak"]["score"],
                first_identical_turns=changes["identical_prefix"], matching_pictures_and_actions=CHECK["matching_turns"](left, right),
                matching_prefix_relay_ms=PAIR["matched_relay_ms"](left, {f: right[f] for f in prefix}),
                first_changed_reply_on_shared_picture=fork)


def check_replay_receipts(refs, new):
    tools = run_path(str(QUAL / "partial-readings/measure.py"))
    april24 = tools["read_game"]("april-reading-diagnostic", QUAL / "partial-readings")
    games = {"april-17-parent": refs["parent"], "april-17-candidate": refs["candidate"],
             "april-reading-diagnostic": april24}
    reports = json.loads((HERE / "cross-replay.json").read_bytes())
    assert reports.keys() == games.keys()
    counts = {}
    for name, (_, rows, _, job) in games.items():
        report = reports[name]["tested"]
        assert reports[name]["recorded_notebook"] == job["notebook"]
        assert report["notebook"] == new[3]["notebook"] and report["requested_frame"] == max(rows)
        count = report["matching_turns"]
        assert 0 <= count <= len(rows) and report["controls_sha256"] == tools["transcript"](rows, count)
        if name == "april-17-candidate":
            frame = (count + 1) * 4
            assert report["status"] == "different_action" and frame == report["frame"]
            assert rows[frame]["image_sha256"] == new[1][frame]["image_sha256"]
            assert report["recorded"] == [rows[frame]["tool"], rows[frame]["params"]]
            assert report["replayed"] == [new[1][frame]["tool"], new[1][frame]["params"]] != report["recorded"]
        else:
            assert report["status"] == "matched" and count == len(rows)
        counts[name] = count
    return counts


def check(board="april-17"):
    day, reference, registered = BOARDS[board]
    old_ids = CHECK["SCHEDULE"]["identities"]()
    ids = json.loads((HERE / "identity.json").read_bytes())
    new = read("three-move-detour-" + board, "candidate", day, HERE,
               dict(candidate=ids["candidate"], candidate_agent=ids["agent_sha256"]))
    refs = {role: read(reference + "-" + role, role, day, QUAL, old_ids) for role in ("parent", "candidate")}
    summary, rows, files, job = new
    attempts = json.loads(files["practice.json"])["maze_attempts"]
    peaks = [POINTS["checked_point"](files, a["peak"], rows) for a in attempts if a["peak"]]
    vs = dict(installed=compare(refs["parent"], new), previous_trial=compare(refs["candidate"], new))
    threshold = max(registered, *(ref[0]["peak"]["score"] for ref in refs.values()))
    result = dict(notebook=job["notebook"], date=job["date"], opening_walls_sha256=summary["opening_walls_sha256"],
                  registered_floor=threshold, game_seconds=summary["game_seconds"],
                  controls=summary["controls"], delivered=summary["turn_count"], full_and_clean=summary["full_and_clean"],
                  pictured_peak=summary["peak"], life_peaks=[p["score"] for p in peaks], comparisons=vs,
                  passed=summary["full_and_clean"] and summary["game_seconds"] == 600 and summary["peak"]["score"] >= threshold)
    if board == "april-17":
        result["archived_matching_controls"] = check_replay_receipts(refs, new)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=BOARDS, nargs="?", default="april-17")
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
