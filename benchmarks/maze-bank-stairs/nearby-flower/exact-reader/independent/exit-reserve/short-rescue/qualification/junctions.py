"""Trace the first different move on each of the three registered maze boards."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
WALK = run_path(str(HERE.parents[6] / "maze-exits" / "maze_pixels.py"))["walking_distances"]
TRACES = {"april-regression": "april-24-decision.json", "september-regression": "september-decision.json",
          "april-17": "april-17-decision.json"}


def check(board, trace_name):
    result = json.loads((HERE / (board + ".json")).read_bytes())
    trace = json.loads((HERE / trace_name).read_bytes())
    fork = result["comparison"]["first_changed_reply_on_shared_picture"]
    cut = fork["frame"]
    expected = json.loads((HERE.parent / "identity.json").read_bytes())
    assert trace["notebook"] == expected["candidate"]
    jpeg_digest = None
    with tarfile.open(HERE / (board + "-candidate.tar.xz"), "r|xz") as archive:
        for item in archive:
            if item.name == f"fork-{cut}.jpg":
                jpeg_digest = sha256(archive.extractfile(item).read()).hexdigest()
            elif item.name == "turns.jsonl":
                rows = {r["frame"]: r for r in map(json.loads, archive.extractfile(item))}
    turn = rows[cut]
    assert jpeg_digest == turn["image_sha256"] == fork["jpeg_sha256"]
    call, = trace["stairs_calls"]
    assert call["frame"] == trace["requested_frame"] == cut
    assert call["player"] == turn["maze_tiles"].index("@") and call["stairs"] == turn["maze_tiles"].index(">")
    assert call["charge"] == turn["hud"]["battery"]
    distances = WALK(turn["maze_tiles"])
    assert distances["stairs"] == 1 and (distances["battery"] is None or distances["battery"] >= call["charge"])
    assert (call["proposed"], call["returned"]) == (fork["parent_key"], fork["trial_key"])
    assert trace["status"] == "matched" and trace["matching_turns"] == cut // 4
    transcript = sha256()
    for f in range(4, cut + 1, 4):
        r = rows[f]
        transcript.update(json.dumps([f, r["image_sha256"], r["tool"], r["params"]],
                                     sort_keys=True, separators=(",", ":")).encode() + b"\n")
    assert trace["controls_sha256"] == transcript.hexdigest()
    assert result["comparison"]["identical_prefix"] == trace["matching_turns"] - 1
    visits = {}
    for role in ("selected", "candidate"):
        evidence = fork["next_room"][role]
        first = evidence["first_delivery"]
        visits[role] = dict(seconds_to_next_floor=round(first["seconds"] - turn["seconds"], 1),
                            food_gained_before_exit=first["nutrients"] - turn["hud"]["nutrients"],
                            first_life_peak=result[role]["first_life_peak"]["score"],
                            ten_minute_peak=result[role]["peak"]["score"])
    return dict(date=result["day"], frame=cut, seconds=turn["seconds"], floor=turn["hud"]["floor"],
                charge=call["charge"], pictured_steps=distances, proposed=call["proposed"], stair_move=call["returned"],
                checked_controls=trace["matching_turns"], partial_readings_used=trace["partial_readings_used"],
                outcomes=visits)


if __name__ == "__main__":
    print(json.dumps([check(board, trace) for board, trace in TRACES.items()], indent=2))
