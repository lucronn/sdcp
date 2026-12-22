"""Check a stationary camera rotation and later head-on walks in the original game."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


def command(turn):
    if turn["tool"] != "sequence":
        return None
    steps = turn["params"]["steps"]
    if len(steps) != 2 or len(steps[0]["keys"]) != 1 or steps[1]["keys"]:
        return None
    return steps[0]["keys"][0], steps[0]["duration_frames"]


def photo(root, digest):
    data = (root / "pictures" / (digest + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == digest
    return Image.open(BytesIO(data)).convert("RGB")


def camera_patch(root, packet):
    # Exclude the timer above the walls and any web page outside the camera.
    with photo(root, packet["image"]) as image:
        assert image.size == (1000,760)
        view = image.crop((204,205,796,670)).resize((96,76), Image.Resampling.BOX)
        return np.asarray(view).astype(np.int16)


def difference(left, right):
    return float(np.abs(left - right).mean())


def wall_height(root, digest):
    with photo(root,digest) as image:
        field = np.asarray(image).astype(np.int16)
    # The April and July practice cameras place the horizon at y=380.
    center = field[380:680,496:505]
    match = (np.abs(center[1:] - [220,220,220]) <= 17).all(axis=2)
    heights = np.where(match.any(axis=0), 1 + match.argmax(axis=0), 300)
    return float(np.median(heights)), np.median(center[0],axis=0)


def survey(root):
    packets = json.loads((root / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (root / "turns.jsonl").read_bytes().splitlines()]
    frames = {round(sec * 20): digest for packet in packets for sec,digest in packet["recent"]}
    for turn,packet in zip(turns, packets, strict=True):
        assert turn["image_sha256"] == packet["image"] and turn["frame"] == packet["frame"]
    active = [(i,command(turn)) for i,turn in enumerate(turns) if turn["tool"] != "skip"]
    sweep, reversal = [], None
    for i,move in active:
        if move == ("ArrowRight",3):
            sweep.append(i)
        else:
            reversal = i if move and move[0] == "ArrowLeft" and move[1] % 3 == 0 else None
            break
    rotation = {"initial_three_frame_turns":len(sweep),"confirmed":False}
    if reversal is not None and len(sweep) >= 10:
        images = [camera_patch(root,packets[j]) for j in sweep+[reversal]]
        period = None
        errors = []
        for interval in range(8,len(images)-2):
            start = len(images)-3-interval
            sample = [difference(a,b) for a,b in zip(images[start:start+3], images[-3:])]
            shared = len(images)-interval
            mismatch = sum(difference(images[i],images[i+interval]) >= 2. for i in range(shared))
            if max(sample) < 2. and mismatch <= min(1,shared//4):
                period, errors = interval, sample
                break
        distinct = []
        for view in images[:-3]:
            if all(difference(view,old)>3 for old in distinct):
                distinct.append(view)
        acknowledged = all(turns[i+1]["previous"].get("ok") is True for i in sweep)
        full = period*3 if period else None
        passed = period is not None and len(distinct) >= 6 and acknowledged
        start = len(images)-3-period if period else 0
        rotation.update(confirmed=passed, first_view_seconds=turns[sweep[start]]["seconds"],
                        returning_view_seconds=turns[sweep[-2]]["seconds"],
                        degrees_360_hold_frames=full, quarter_turn_hold_frames=full/4 if full else None,
                        distinct_wall_views=len(distinct), three_return_errors_rgb=errors)
    walks = []
    for (i,move),(j,_) in zip(active,active[1:]):
        if not move or move[0] != "w":
            continue
        ack = turns[i+1]["previous"]
        if not ack.get("ok") or ack.get("tool") != "sequence":
            continue
        first, last = turns[i]["frame"], turns[j]["frame"]
        if any(f not in frames for f in range(first,last+1)) or ack["run_frame"] >= last:
            continue
        a, before = wall_height(root,frames[first])
        b, after = wall_height(root,frames[last])
        # Same colored front face with a larger central projection under a forward-only command.
        if b-a >= 8 and np.max(np.abs(before-after)) <= 12 and max(before)-min(before) >= 24:
            walks.append({"start_seconds": first/20, "finish_seconds":last/20,
                          "key_frames":move[1], "ack_frame":ack["run_frame"],
                          "before_height_px":a,"after_height_px":b,
                          "before_jpeg":frames[first],"after_jpeg":frames[last]})
    return {"notebook":json.loads((root/"practice.json").read_bytes())["notebook_sha256"],
            "rotation":rotation, "pictured_forward_approaches":walks}


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("recording",type=Path)
    cli.add_argument("--check",type=Path)
    args=cli.parse_args()
    result=survey(args.recording)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("The original camera reproduces the rotation and pictured forward approaches.")
    else:
        print(json.dumps(result,indent=2))
