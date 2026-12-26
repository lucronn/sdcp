"""Trace a single delayed flap through the game's accepted action and original camera."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from scores import digit_templates, fixed_counter
from verify import delay


def audit(records, kit, diagnostic_book):
    sys.path[:0] = [str(kit), str(HERE.parents[2] / "unfamiliar-paddle")]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client

    serialize = Client("127.0.0.1").serialize_request
    digits = digit_templates(records / "dev-3")
    names = ("last-author-before", "one-action", "last-author-after")
    books = (json.loads((HERE.parent / "package.json").read_bytes())["notebook"],
             diagnostic_book, json.loads((HERE / "package.json").read_bytes())["notebook"])
    frames, turns, scores = {}, {}, {}
    for name, book in zip(names, books, strict=True):
        folder = records / name
        game = json.loads((folder / "practice.json").read_bytes())
        assert game["notebook_sha256"] == book and game["seed"] == 2015474729
        assert game["practice_date"] == "2031-03-11" and game["practice_seed_salt"] == "flight-last-author-v4"
        assert game["steps"] == 149 and not any(game[k] for k in ("dropped", "refused", "agent_errors"))
        turns[name] = {t["frame"]: t for t, *_ in camera_turns(folder, game["steps"], serialize)}
        packets = json.loads((folder / "pictures.json").read_bytes())
        frames[name] = {round(t * 20): key for p in packets for t, key in p["recent"]}
        assert set(frames[name]) == set(range(1, 597))
        scores[name] = fixed_counter(folder, digits)
        assert scores[name]["unreadable"] == 0
    old, single, revised = names
    def action(name, tick):
        t = turns[name][tick]
        return t["tool"], t["params"]
    def difference(a, b, table, read):
        return next((i for i in sorted(table[a]) if read(a, i) != read(b, i)), None)
    def camera(a, b):
        return difference(a, b, frames, lambda n, i: frames[n][i])
    def controls(a, b):
        return difference(a, b, turns, action)

    assert controls(old, single) == controls(old, revised) == 252
    assert [delay(turns[name][252]) for name in names] == [1, 2, 2]
    assert action(single, 252) == action(revised, 252)
    receipt = turns[single][256]["previous"]
    assert receipt["tool"] == "sequence" and receipt["ok"] and not receipt["error"]
    first_changed = camera(old, single)
    later_decision = controls(single, revised)
    later_picture = camera(single, revised)
    assert first_changed is not None and 252 < first_changed <= 277
    assert frames[old][252] == frames[single][252] == frames[revised][252]
    assert later_decision > 277 and later_picture > 277
    return {
        "notebook": dict(zip(names, books)),
        "seed": 2015474729, "fps": 20, "changed_decision": 252,
        "original_delay_frames": 1, "intervention_delay_frames": 2,
        "shared_jpeg_at_decision": frames[old][252],
        "accepted_sequence": {k: receipt[k] for k in ("tool","ok","received_frame","run_frame","frame")},
        "first_camera_difference_from_original": first_changed,
        "first_later_control_difference_from_revised": later_decision,
        "camera_matches_revised_through": later_picture - 1,
        "scores": scores,
    }


if __name__ == "__main__":
    records, kit, book = sys.argv[1:]
    print(json.dumps(audit(Path(records), Path(kit), book), indent=2))
