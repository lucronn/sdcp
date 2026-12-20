"""Compare the late July arrow with the registered profiled game and its original input."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCH = HERE.parents[3]
sys.path[:0] = [str(BENCH / "unfamiliar-paddle"), str(BENCH / "maze-exits")]
from check_circuits import circuit, compare
from check_external import contents
from maze_pixels import counters

reply_intervals = run_path(
    str(BENCH / "decision-timing/notebook-cpu/practice_timing.py")
)["reply_intervals"]
DAY = "2026-07-23"


def load(path):
    return json.loads(path.read_bytes())


def check():
    ids = load(STUDY / "identity.json")
    job = load(HERE / "job.json")
    assert (job["host"], job["date"], job["notebook"]) == ("mac", DAY, ids["candidate"])
    assert job["start_ns"] >= load(STUDY / "mac/profiled.job.json")["end_ns"]
    assert job["end_ns"] > job["start_ns"] and job["timed_frame"] == 11960
    first = STUDY / "mac" / (DAY + "-trial.tar.xz")
    second = HERE / "profiled.tar.xz"
    a, ta = circuit(first, ids["candidate"], {"blarglike"}, 600)
    b, tb = circuit(second, ids["candidate"], {"blarglike"}, 600)
    assert a["served"] == b["served"] and b["served"]["agent"] == ids["candidate_agent"]
    archived = contents(second)
    raw = json.loads(archived["practice.json"])
    (episode,) = json.loads(archived["gga_run_details.json"])["per_game_results"]
    left, right = ta["blarglike"], tb["blarglike"]
    original, repeat = a["games"]["blarglike"], b["games"]["blarglike"]
    assert original["seed"] == repeat["seed"] == episode["seed"]
    registry = range(4, 12000, 4)
    events = [
        json.loads(x) for x in archived["notebook/agent-timings.jsonl"].splitlines()
    ]
    joined = [json.loads(x) for x in archived["decision-timings.jsonl"].splitlines()]
    session = next(iter(right.values()))["gateway_clock"]["session"]
    samples = {}
    for row, event, timing in zip(right.values(), events, joined, strict=True):
        frame = row["frame"]
        assert frame == event["frame"] == timing["frame"]
        assert row["seconds"] == event["seconds"] and all(
            timing[k] == v for k, v in event.items()
        )
        assert event["ok"] == (not row.get("agent_error"))
        assert timing["intervals"] == reply_intervals(row, event, session)
        assert timing["relay_ms"] == row["relay_ms"]
        samples[frame] = timing
    frames = list(right)
    following = dict(zip(frames, frames[1:]))

    def profile(frame):
        row, timing = right[frame], samples[frame]
        next_frame = following.get(frame)
        return dict(
            frame=frame,
            seconds=row["seconds"],
            picture=row["image_sha256"],
            action=[row["tool"], row["params"]],
            round_trip_ms=row["relay_ms"],
            intervals_ms={
                k.removesuffix("_ns"): round(v / 1e6, 3)
                for k, v in timing["intervals"].items()
            },
            callback_cpu_ms=round(timing["agent_thread_cpu_ns"] / 1e6, 3),
            next_frame=next_frame,
            acknowledgement=right[next_frame]["previous"]
            if next_frame is not None
            else None,
        )

    target = job["timed_frame"]
    # The observer chooses by the unrounded clock. At published precision a tie is valid.
    pictures = {
        int(name[6:-4]): data
        for name, data in archived.items()
        if name.startswith("timed-") and name.endswith(".jpg")
    }
    requested = {target - 4, target, target + 4} & right.keys()
    assert requested <= pictures.keys()
    other = pictures.keys() - requested
    assert len(other) <= 1
    longest = (
        next(iter(other))
        if other
        else max(pictures, key=lambda frame: right[frame]["relay_ms"])
    )
    assert right[longest]["relay_ms"] == max(r["relay_ms"] for r in right.values())
    for frame, data in pictures.items():
        assert sha256(data).hexdigest() == right[frame]["image_sha256"]
        if right[frame].get("hud"):
            with Image.open(BytesIO(data)) as image:
                assert counters(image.convert("RGB")) == right[frame]["hud"]
    with Image.open(BytesIO(archived["best.jpg"])) as image:
        peak = counters(image.convert("RGB"))
    assert all(raw["displayed_peak"][k] == v for k, v in peak.items())
    gap_frames = [n for n, nxt in following.items() if nxt > n + 4]
    baseline = left[target]
    same = target in right and all(
        baseline[k] == right[target][k] for k in ("image_sha256", "tool", "params")
    )
    return dict(
        notebook=ids["candidate"],
        first_attempt_turns=len(left),
        first_attempt_missing=sorted(set(registry) - left.keys()),
        first_attempt_target=dict(
            frame=target,
            picture=baseline["image_sha256"],
            action=[baseline["tool"], baseline["params"]],
            round_trip_ms=baseline["relay_ms"],
        ),
        repeat_turns=len(right),
        repeat_missing=sorted(set(registry) - right.keys()),
        repeat_peak=peak,
        repeat_errors=repeat["errors"],
        refused=repeat["refused"],
        dropped=repeat["dropped"],
        organizer_action_errors=episode["action_errors"],
        launcher_exit=job["exit"],
        paired=compare(ta, tb)["blarglike"],
        same_target_picture_and_action=same,
        target_repeat=profile(target) if target in right else None,
        comparable_target_round_trip_ms=[
            baseline["relay_ms"],
            right[target]["relay_ms"],
        ]
        if same
        else None,
        slowest_reply=profile(longest),
        preceding_gap_replies=[
            dict(profile(n), missing=list(range(n + 4, following[n], 4)))
            for n in gap_frames
        ],
        retained_pictures=sorted(pictures),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
