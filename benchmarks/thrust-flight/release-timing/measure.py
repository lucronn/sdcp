"""Compare each flight with the released player on the identical October, September or November seed."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import commands, differences
from referee import check, read_scene

CONFIG = json.loads((HERE / "protocol.json").read_bytes())


def final_approach(folder, frame):
    packets = json.loads((folder / "pictures.json").read_bytes())
    (key,) = [
        key
        for packet in packets
        for seconds, key in packet["recent"]
        if round(seconds * 20) == frame
    ]
    center, gates, over = read_scene(
        (folder / "pictures" / (key + ".jpg")).read_bytes()
    )
    assert center and not over
    gate = min(
        (gate for gate in gates if gate[0] > center[0]), key=lambda gate: gate[0]
    )
    release = max(
        c["frame"]
        for c in commands(folder)
        if c["frame"] <= frame and c["tool"] == "key_up"
    )
    # The referee measures the camera at half resolution. Return original 800 × 600 coordinates.
    return dict(
        frame=frame,
        picture=key,
        last_release_frame=release,
        center=[2 * n for n in center],
        upper_rim_y=2 * gate[2],
        gate_left=2 * gate[0],
        pixels_above_opening=2 * (gate[2] - center[1]),
    )


def compare(originals, trials):
    results = {}
    for case in CONFIG["courses"]:
        old = originals / (case + "-lookahead")
        new = trials / (case + "-earlier")
        control = check(originals, case, "lookahead", CONFIG["parent"], folder=old)
        trial = check(trials, case, "earlier", CONFIG["trial"], folder=new)
        assert control["seed"] == trial["seed"]
        assert all(
            control["first_gate"][k] == trial["first_gate"][k]
            for k in ("frame", "upper", "lower")
        )
        first_change = differences(old, new)
        assert first_change and first_change["same_picture"]
        passed = (
            control["clean"]
            and trial["clean"]
            and trial["gates"] >= CONFIG["min_gates"][case]
            and (case not in CONFIG["must_still_be_flying"] or not trial["endings"])
        )
        results[case] = dict(
            released=control,
            earlier=trial,
            first_change=first_change,
            passed=bool(passed),
        )
        if case == "B":
            frame = control["endings"][0]["frame"] - 1
            results[case]["last_approach"] = {
                "released": final_approach(old, frame),
                "earlier": final_approach(new, frame),
            }
    return {
        "courses": results,
        "passed_three_courses": all(row["passed"] for row in results.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("trials", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = json.loads(json.dumps(compare(args.originals, args.trials)))
    target = HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(target.read_bytes())
    print(
        {
            case: [row[role]["gates"] for role in ("released", "earlier")]
            for case, row in result["courses"].items()
        }
    )
