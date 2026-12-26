"""Read both pairs of publicly replayed Ubuntu games through the organizer camera."""
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from scores import fixed_counter, printed_counter


def native_digits(calibration, anchor_file):
    anchors = json.loads(anchor_file.read_bytes())
    refs = {}
    packets = json.loads((calibration / "pictures.json").read_bytes())
    pictures = {p["frame"]: p["image"] for p in packets}
    for digit, (tick, key) in anchors.items():
        raw = (calibration / "pictures" / (key + ".jpg")).read_bytes()
        assert pictures[tick] == key == sha256(raw).hexdigest()
        refs[int(digit)] = printed_counter(raw)[0]
    return refs


def check(root, kit, calibration, studies=(HERE.parent, HERE), *, report_schedule=False, extra_calibration=None):
    sys.path[:0] = [str(kit), str(HERE.parents[2] / "unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    from camera_replay import camera_turns
    serialize = Client("127.0.0.1").serialize_request
    refs = native_digits(calibration, HERE / "ubuntu-anchors.json")
    by_case = {name:native_digits(folder, labels) for name,(folder, labels) in (extra_calibration or {}).items()}
    cases = json.loads((HERE / "cases.json").read_bytes())
    result = {}
    for case in cases:
        if case["name"] not in {"third-author", "last-author"}:
            continue
        for suffix, study in zip(("before", "after"), studies, strict=True):
            name = f"{case['name']}-{suffix}"
            folder = root / name
            summary = json.loads((folder / "practice.json").read_bytes())
            book = json.loads((study / "package.json").read_bytes())["notebook"]
            assert summary["notebook_sha256"] == book
            assert summary["practice_date"] == case["day"] and summary["practice_seed_salt"] == case["salt"]
            assert not any(summary[k] for k in ("agent_errors", "refused", "dropped"))
            turns = [t for t, *_ in camera_turns(folder, summary["steps"], serialize)]
            expected = list(range(4, 597, 4))
            received = [t["frame"] for t in turns]
            missing = sorted(set(expected) - set(received))
            assert received == sorted(set(received)) and set(received) <= set(expected)
            if not report_schedule:
                assert not missing
            assert all(t["previous"]["ok"] for t in turns[1:])
            packets = json.loads((folder / "pictures.json").read_bytes())
            assert [packets[0]["info"][k] for k in ("width", "height")] == case["viewport"]
            scores = fixed_counter(folder, by_case.get(case["name"], refs))
            if scores["unreadable"] or (not report_schedule and scores["camera_frames"] != 596):
                raise ValueError(f"{name}: {scores['unreadable']} unreadable, {scores['camera_frames']} camera frames")
            previous = 0
            for change in scores["changes"]:
                assert change["score"] in (0, previous + 1)
                previous = change["score"]
            result[name] = {**scores, "steps": len(turns), "accepted_receipts": len(turns) - 1,
                            "seed": summary["seed"], "book": book}
            if report_schedule:
                result[name]["missing_decisions"] = missing
                result[name]["complete_camera"] = not missing and scores["camera_frames"] == 596
    return result


if __name__ == "__main__":
    print(json.dumps(check(*map(Path, sys.argv[1:])), indent=2))
