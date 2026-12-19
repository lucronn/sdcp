"""Independently read the first and final boards and status lines in the public video."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

from spectator import read_archive
from split_lines import PREVIOUS
sys.path[:0] = [str(PREVIOUS), str(PREVIOUS.parent)]
from check_outcomes import board_state, opening
from read_status import read_status


def compare_viewer(folder, native_reader=None, archive=None):
    data, photos = read_archive(archive or folder / "spectator.tar.xz")
    with TemporaryDirectory() as scratch:
        frames = data["frames"]
        x, y, right, bottom = data["crop"]
        boxes = data["viewport"]
        assert boxes == json.loads((folder / "viewport.json").read_bytes())
        moves = read_status(folder / "status-after.png", native_reader)
        assert all(a["seq"] < b["seq"] and a["ns"] < b["ns"] for a,b in zip(frames, frames[1:]))
        def read(frame):
            im = Image.open(BytesIO(photos[frame["crop"]]))
            assert im.size == (right-x, bottom-y)
            def area(name):
                left, top, width, height = boxes[name]
                return im.crop((left-x, top-y, left+width-x, top+height-y))
            path = Path(scratch) / "message.png"
            area("status").save(path)
            label = read_status(path, native_reader)
            return board_state(area("board"), boxes["columns"]), label
        initial, first = read(frames[0])
        final, last = read(frames[-1])
        assert initial == board_state(opening(folder), boxes["columns"])
        assert first["moves"] == 0 and not first["completed"]
        assert (last["moves"], last["completed"]) == (moves["moves"], moves["completed"])
        assert last["completed"] == (final.bit_count() == boxes["columns"] * boxes["rows"])
    result = {"frames": len(frames), "different_crops": len(photos),
              "seconds": round((frames[-1]["ns"]-frames[0]["ns"])/1e9, 2),
              "first_lit": initial.bit_count(), "last_lit": final.bit_count(),
              "first_counter": first["moves"], "last_counter": last["moves"],
              "completion_visible": last["completed"]}
    if "recorded_frames" in data:
        result["original_viewer_frame_count"] = data["recorded_frames"]
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--native-reader", type=Path)
    cli.add_argument("--archive", type=Path)
    print(json.dumps(compare_viewer(**vars(cli.parse_args())), indent=2))
