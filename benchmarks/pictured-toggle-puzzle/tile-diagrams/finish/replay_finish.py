"""Replay the real extra press and exercise false, rejected and reset outcomes."""

import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_archives import records
from verify import board_state


def load_policy(path):
    spec = importlib.util.spec_from_file_location("finish_policy", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TogglePuzzle(True)


def observe(policy, image, frame, seconds, receipt):
    obs = SimpleNamespace(
        info={"width": 248, "height": 248},
        frame=frame,
        elapsed_s=seconds,
        last_action=receipt,
    )
    return policy.decide(image, obs)


def verify():
    folder = HERE.parent / "repeat-fixed"
    rows, images, _ = records(folder)
    old = load_policy(HERE.parent / "tile_toggle.py")
    trial = load_policy(HERE / "tile_toggle.py")
    rejected = load_policy(HERE / "tile_toggle.py")
    reset = load_policy(HERE / "tile_toggle.py")
    clicks = [i for i, row in enumerate(rows) if row["tool"] == "click"]
    winning, extra = clicks[-2:]
    assert len(clicks) == 11
    for i, row in enumerate(rows[: extra + 1]):
        picture = images[row["image"]]
        args = picture, row["frame"], row["elapsed_s"], row["last_action"]
        assert observe(old, *args) == (row["tool"], row["params"])
        action = observe(trial, *args)
        if i < extra:
            assert action == (row["tool"], row["params"])
        else:
            assert action == ("skip", {})
        observe(reset, *args)
        if i <= winning:
            observe(rejected, *args)
        if i == winning:
            forecast = trial.forecast.copy()
            assert forecast["calibrated"] and forecast["expected"] == (1 << 25) - 1
    boundary = rows[extra]
    pending = trial.pending
    assert (
        pending is not None
        and trial.acknowledged
        and trial.finish_until > boundary["elapsed_s"]
    )
    assert board_state(images[boundary["image"]], 5).bit_count() == 9

    # The real board history diverges at the withheld press. Use a deliberately
    # persistent copy of that non-target picture to test recovery after expiry.
    false = []
    for step in range(1, 18):
        frame = boundary["frame"] + step * 4
        seconds = boundary["elapsed_s"] + step * 0.2
        tool, _ = observe(
            trial,
            images[boundary["image"]],
            frame,
            seconds,
            {"frame": frame, "tool": "skip", "ok": True},
        )
        if tool == "click":
            false.append(seconds - rows[winning]["elapsed_s"])
            break
    assert len(false) == 1 and 2.5 <= false[0] < 3.3

    source = rows[winning]
    retries = []
    for step in range(1, 8):
        frame = source["frame"] + step * 4
        receipt = {
            "tool": "click" if step == 1 else "skip",
            "ok": step != 1,
            "frame": frame,
        }
        tool, _ = observe(
            rejected,
            images[source["image"]],
            frame,
            source["elapsed_s"] + step * 0.2,
            receipt,
        )
        assert rejected.finish_until == 0
        if tool == "click":
            retries.append(step * 0.2)
            break
    assert len(retries) == 1 and retries[0] < 2.5
    observe(reset, images[source["image"]], 1, 0.0, None)
    assert reset.finish_until == 0 and reset.pending is None
    return dict(
        matched_prior_turns=extra,
        matched_prior_clicks=len(clicks) - 1,
        winning_frame=source["frame"],
        predicted_lit=25,
        next_input_lit=9,
        original_next_action=boundary["tool"],
        trial_next_action=action[0],
        seconds_to_extra=round(boundary["elapsed_s"] - source["elapsed_s"], 3),
        synthetic_persistent_contradiction_resumed_s=round(false[0], 3),
        synthetic_rejected_action_retried_s=round(retries[0], 3),
        episode_reset_cleared_wait=True,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
