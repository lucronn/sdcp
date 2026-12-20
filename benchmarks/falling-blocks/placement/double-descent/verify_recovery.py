"""Find the first changed input and its pictured effect in the two fresh Mac runs."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rotation"))
from rotations import clockwise, normalized
from check_games import contents, history
from measure import board


def verify(root=HERE):
    evidence = json.loads((root / "reacquire/stall.json").read_bytes())[
        "first_recovery"
    ]
    files = [
        contents(root / f / "mac-candidate.tar.xz") for f in ("confirmed", "reacquire")
    ]
    timeline = [history(f) for f in files]
    turns = [
        {t["frame"]: t for t in map(json.loads, f["turns.jsonl"].splitlines())}
        for f in files
    ]
    old, new = turns
    keys = sorted(old.keys() & new.keys())
    frame = next(
        (
            t
            for t in keys
            if (old[t]["tool"], old[t]["params"]) != (new[t]["tool"], new[t]["params"])
        ),
        None,
    )
    report = dict(frame=frame, confirmed=False)
    if frame is None or frame not in range(2076, 2085) or frame != evidence["frame"]:
        return report
    report["same_pictures_through_recovery"] = all(
        timeline[0].get(t) == timeline[1].get(t) for t in range(1, frame + 1)
    )
    a, b = old[frame], new[frame]
    report.update(previous=a["tool"], candidate=b["params"])
    receipt = new[frame + 4]["previous"]
    if not (
        report["same_pictures_through_recovery"]
        and old.keys() == new.keys()
        and a["tool"] == "skip"
        and (b["tool"], b["params"]) == ("press_key", {"key": "ArrowUp"})
        and receipt["ok"]
        and receipt["tool"] == "press_key"
        and receipt["frame"] == frame + 4
        and not any(receipt.get(k) for k in ("error", "dropped", "replaced", "notice"))
    ):
        return report

    def cells(i, t):
        return board(files[i]["pictures/" + timeline[i][t] + ".jpg"], (848, 720))[0]

    shape = frozenset((y, x) for x, y in evidence["current_piece"])
    assert evidence["picture"] == timeline[0][frame] and shape <= cells(0, frame)
    fixed = cells(0, frame) - shape
    assert len(fixed) == evidence["known_pile_cells"] + 4
    initial = normalized(shape)
    end = new[frame + 8]["previous"]["frame"]
    assert end == frame + 8
    for t in range(receipt["frame"], end + 1):
        left, right = (cells(i, t) for i in (0, 1))
        if (
            fixed <= left
            and fixed <= right
            and len(left - fixed) == len(right - fixed) == 4
        ):
            if (
                normalized(left - fixed) == initial
                and normalized(right - fixed) == clockwise(initial) != initial
            ):
                report.update(
                    confirmed=True,
                    applied=receipt["frame"],
                    turned=t,
                    previous_picture=timeline[0][t],
                    candidate_picture=timeline[1][t],
                    fixed_cells=len(fixed),
                )
                break
    return report
