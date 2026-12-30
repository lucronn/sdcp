"""Locate the first changed decision, applied key and different JPEG in the JUMP ON rematch."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys


def camera(folder, card):
    from panel import digest, read

    assert all(digest(folder / k) == v for k, v in card["evidence"].items())
    packets = read(folder / "pictures.json")
    turns = [json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()]
    assert len(packets) == len(turns) == card["steps"] == 299
    pictures, actions, presses = [], [], []
    for index, (packet, turn) in enumerate(zip(packets, turns, strict=True)):
        assert packet["frame"] == turn["frame"] == 4 * (index + 1)
        assert len(packet["recent"]) == 4
        for seconds, key in packet["recent"]:
            assert seconds == (len(pictures) + 1) / 20
            assert digest(folder / "pictures" / (key + ".jpg")) == key
            pictures.append(key)
        actions.append((turn["tool"], turn["params"]))
        if index == 0:
            continue
        previous = turns[index - 1]
        receipt = turn["previous"]
        assert receipt["ok"] and receipt["tool"] == previous["tool"]
        if previous["tool"] == "press_key":
            assert previous["params"] == {"key": "Space", "hold_ms": 100}
            assert packet["held"]["keys"] == ["Space"]
            assert packet["frame"] == previous["frame"] + 4
            presses.append(dict(sent=previous["frame"], applied_after=packet["frame"]))
        else:
            assert previous["tool"] == "skip" and not packet["held"]["keys"]
    return pictures, actions, presses


def compare(benchmarks, study):
    from evidence import Recordings
    from panel import digest, read

    old = benchmarks / "round-entry/one-key/games/jumpon"
    new = study / "rematch/jumpon"
    before, after = read(old / "result.json"), read(new / "result.json")
    proof = read(study / "ablation.json")
    assert digest(old / "result.json") == after["previous"] == proof["previous"]
    assert digest(new / "result.json") == proof["rematch"]
    assert digest(new / "capture.json") == after["capture"]
    assert digest(old / "pictures.tar.xz") == before["archive"]["sha256"]
    assert digest(new / "pictures.tar.xz") == read(new / "capture.json")["archive"]["sha256"]
    replay = read(study / "repeat.json")["games"]["jumpon"]
    assert replay["result"] == proof["rematch"] and replay["matched"] == 299
    feedback = replay["feedback"]
    assert feedback["confirmed"] == 3 and len(feedback["schedules"]) == 4
    archive = Recordings(benchmarks)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive.restore(old / "pictures.tar.xz", before["order"], root)
        archive.restore(new / "pictures.tar.xz", ["r29"], root)
        left, prior, early = camera(root / "r28", before["players"]["r28"])
        right, later, delayed = camera(root / "r29", after["player"])
    reply = next(i * 4 for i, (a, b) in enumerate(zip(prior, later, strict=True), 1) if a != b)
    frame = next(i for i, (a, b) in enumerate(zip(left, right, strict=True), 1) if a != b)
    assert reply == proof["prefix"]["first_difference"] == proof["enabled_on_old"]["change"]
    assert frame > proof["prefix"]["matched_pictures"]
    assert proof["disabled_on_old"]["matched"] == proof["enabled_on_new"]["matched"] == 299
    assert [p["sent"] for p in delayed] == [p["sent"] for p in feedback["presses"] if p["sent"] < 1196]
    first = next(p for p in early if p["sent"] >= reply)
    second = next(p for p in delayed if p["sent"] >= reply)
    assert first["sent"] == reply < second["sent"]
    launch = feedback["schedules"][-1]
    assert launch["choice"] < reply and launch["longest_mean"] == proof["first_choice_change"]["motion"]
    assert launch["plan"] == proof["first_choice_change"]["with_points"]
    assert first["applied_after"] - launch["launch"] == launch["longest_mean"][0]
    assert second["applied_after"] - launch["launch"] == launch["plan"][0]
    rows = []
    for attempt in feedback["schedules"]:
        assert attempt["peak"]["agrees"] and attempt["zero"]["agrees"]
        at = attempt["peak"]["frame"]
        active = attempt.get("active_frames")
        rows.append(dict(gap_ms=50 * attempt["plan"][0], choice=attempt["choice"],
                         motion_ms=50 * active if active else None, points=attempt["peak"]["value"],
                         confirmed=at, pictures=right[at - 2:at]))
    return dict(fps=20, first_changed_decision=reply, matching_actions=reply // 4 - 1,
                matching_pictures=frame - 1, first_new_picture=frame,
                r28=first, r29=second, delay_ms=(second["sent"] - reply) * 50,
                score_area=feedback["digits"]["box"], attempts=rows,
                old_best=before["players"]["r28"]["scores"]["60"]["points"],
                timer_best=before["players"]["periodic"]["scores"]["60"]["points"],
                new_best=after["player"]["scores"]["60"]["points"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("study", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args = parser.parse_args()
    sys.path.insert(0, str(args.benchmarks.resolve() / "round-entry/one-key"))
    print(json.dumps(compare(args.benchmarks, args.study), indent=2, allow_nan=False))
