"""Run altered controls and unchanged photos through the actual ordered-pair check."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from replay import inspect_order


def check(source, archive):
    sys.path.insert(0, str(source))
    from agent import cave_image
    from heading import SmelterHeading
    fulfilled = (archive / "cave_build_spend-7896.jpg").read_bytes()
    heading = SmelterHeading(fulfilled)
    f = 7888
    turns = {r["frame"]: r for r in map(json.loads, (archive / "turns.jsonl").read_text().splitlines())
             if f <= r["frame"] <= f+32}
    camera = {r["frame"]: r for r in json.loads((archive / "pictures.json").read_bytes()) if r["frame"] in turns}
    known = inspect_order(archive, heading, turns, camera, f)
    assert known["first_camera"]["frame"] == 7893 and known["first_decision"]["frame"] == 7896
    controls = ("changed pointer", "missing Q receipt", "different key", "unchanged offer", "previously completed",
                "click before completed heading")
    for control in controls:
        rows, snapshots = deepcopy(turns), deepcopy(camera)
        if control == "changed pointer":
            snapshots[f+4]["held"]["pointer"][0] += 1
        elif control == "missing Q receipt":
            rows[f+4]["previous"] = {}
        elif control == "different key":
            rows[f]["params"] = {"key": "w"}
        elif control == "unchanged offer":
            for n in snapshots:
                digest = snapshots[f]["image"]
                snapshots[n]["recent"] = [[t, digest] for t, _ in snapshots[n]["recent"]]
                rows[n]["image_sha256"] = snapshots[n]["image"] = digest
        elif control == "previously completed":
            rows[f]["image_sha256"] = snapshots[f]["image"] = snapshots[f+8]["image"]
        else:
            rows[f+4]["tool"] = "click"
        result = inspect_order(archive, heading, rows, snapshots, f)
        assert result["first_camera"] is None and result["first_decision"] is None, control

    # Blank one visible glyph at a time in the calibration photo.
    view = cave_image(fulfilled, bands=True).full()
    checked = []
    for index, letter in enumerate("Smelter [HP: 100%]"):
        if letter == " ":
            continue
        changed = view.copy()
        left, top = 278+7+8*index, 82+32
        changed.paste((15,24,20), (left, top, left+8, top+13))
        assert not heading.visible(changed, (278,82))
        checked.append(index)
    return {"altered_controls_and_photos_rejected": controls,
            "erased_glyph_positions_rejected": checked,
            "original_observed_camera_frame": known["first_camera"]["frame"]}


if __name__ == "__main__":
    print(json.dumps(check(*map(Path, sys.argv[1:])), indent=2))
