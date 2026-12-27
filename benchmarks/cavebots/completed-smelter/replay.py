"""Check the original camera after every Q on four archived ten-minute games."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image


def original(directory, digest):
    data = (directory / "pictures" / (digest + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == digest
    return data


def point(data, physical):
    with Image.open(BytesIO(data)) as image:
        return tuple(round(c * size / actual)
                     for c, size, actual in zip(physical, (960, 540), image.size, strict=True))


def inspect_order(directory, heading, rows, cameras, f):
    from agent import cave_image
    from cave_excavation import applied
    from cave_practice import read_scene, cave_number
    from heading import smelter_offer
    row = rows[f]
    camera = cameras[f]
    assert camera["image"] == row["image_sha256"]
    before = original(directory, camera["image"])
    pointer = camera["held"]["pointer"]
    hover = point(before, pointer)
    scene, _, hud = read_scene(before)
    resources = [cave_number(hud, x) for x in (123, 416, 749)]
    assert scene == "battle"
    prev_view = cave_image(before, bands=True)
    requested_q = row["tool"] == "press_key" and row["params"] == {"key": "q"}
    offer = requested_q and smelter_offer(prev_view, hover, resources)
    before_heading = heading.visible(prev_view, hover)
    receipt = rows.get(f+4, {}).get("previous", {})
    delivered = applied(receipt, "press_key", f, f+4)
    seen, decision = None, None
    raw_frames, examined, same_pointer = [], 0, True
    for n in range(f + 4, min(f + 32, max(rows)) + 1, 4):
        if n not in cameras:
            break
        record = cameras[n]
        same_pointer = same_pointer and record["held"]["pointer"] == pointer
        if not same_pointer or not delivered:
            break
        if n > f+4 and not (rows[n-4]["tool"] == "skip" and applied(rows[n]["previous"], "skip", n-4, n)):
            break
        batch = record["recent"]
        assert [round(seconds * 20) for seconds, _ in batch] == list(range(n - 3, n + 1))
        for seconds, digest in batch:
            frame = round(seconds * 20)
            if frame < receipt["run_frame"]:
                continue
            assert n-4 < frame <= n
            if frame == n:
                assert digest == rows[n]["image_sha256"] == record["image"]
            view = cave_image(original(directory, digest), bands=True, requested=((hover[1]+30,hover[1]+49),))
            examined += 1
            if heading.visible(view, hover):
                raw_frames.append(frame)
                if offer and not before_heading:
                    if seen is None:
                        seen = {"frame": frame, "photo": digest}
                    if frame == n and decision is None:
                        decision = {"frame": n, "photo": digest}
        if decision:
            break
    return dict(frame=f, point=list(hover), before=camera["image"], resources=resources,
                       previously_completed=before_heading, eligible_smelter=offer,
                       delivered_frame=receipt.get("run_frame") if delivered else None,
                       raw_matching_frames=raw_frames, examined=examined, first_camera=seen, first_decision=decision)


def replay(directory, heading, *, seconds=600):
    rows = {r["frame"]: r for r in map(json.loads, (directory / "turns.jsonl").read_text().splitlines())}
    cameras = {r["frame"]: r for r in json.loads((directory / "pictures.json").read_bytes())}
    report = json.loads((directory / "practice.json").read_bytes())
    assert rows.keys() == cameras.keys() and len(rows) == report["steps"] and report["game_s"] == seconds
    orders = []
    for f, row in rows.items():
        if (row["tool"], row["params"]) != ("press_key", {"key": "q"}):
            continue
        orders.append(inspect_order(directory, heading, rows, cameras, f))
    return orders


def main(source, games):
    sys.path.insert(0, str(source))
    from heading import SmelterHeading
    calibration = games / "full-aug-trial" / "cave_build_spend-7896.jpg"
    scanner = SmelterHeading(calibration.read_bytes())
    scanned = {which: replay(games / which, scanner) for which in
               ("full-aug-trial", "full-aug-released", "full-nov-trial", "full-nov-released")}
    return scanned


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2))
