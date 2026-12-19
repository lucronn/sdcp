"""Count the board spans whose contributing source RGB bytes changed at each reached filter call."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-exact-reuse"))
from verify import refresh_count


def count(archive):
    original = json.loads((HERE.parent / "maze-last-flower-move/asset.json").read_bytes())
    assert sha256(archive.read_bytes()).hexdigest() == original["sha256"]
    with tarfile.open(archive, "r|xz") as source:
        photos = {}
        observations = {}
        for member in source:
            data = source.extractfile(member).read()
            if member.name == "navigator.jsonl":
                observations = {r["frame"]:r["image"] for r in map(json.loads, data.splitlines())}
            else:
                key = sha256(data).hexdigest()
                assert member.name == "pictures/" + key + ".jpg"
                photos[key] = data
    calls = json.loads((HERE / "filter-calls.json").read_bytes())
    summary = json.loads((HERE / "mac-summary.json").read_bytes())
    assert calls["actions_sha256"] == summary["actions_sha256"] and calls["controls"] == len(observations)
    spans = []
    previous = None
    previous_call = None
    tile = 1000 / 22
    left, top = (1600 - 30*tile) / 2, (1000 - 20*tile) / 2
    box = (left, top, left + 30*tile, top + 20*tile)
    full = 480 * 30
    for call in calls["filter_calls"]:
        frame, key = call["current"]
        assert observations[frame] == key
        if previous_call is not None:
            assert frame > previous_call[0]
        with Image.open(BytesIO(photos[key])) as opened:
            assert opened.format == "JPEG" and opened.mode == "RGB" and opened.size == (1600, 1000)
            image = opened.copy()
        if call["prior"] is None:
            updated = full
        else:
            assert previous_call is not None and call["prior"] == previous_call
            updated = refresh_count(previous, image, box)
        spans.append(dict(frame=frame, refreshed=updated))
        previous, previous_call = image, call["current"]
    total = len(spans) * full
    refreshed = sum(item["refreshed"] for item in spans)
    return dict(calls=len(spans), spans_per_board=full, full_cost_spans=total, refreshed=refreshed,
                reused_percent=round(100*(total-refreshed)/total,2),
                median_refreshed=median(item["refreshed"] for item in spans), frames=spans)


if __name__ == "__main__":
    print(json.dumps(count(Path(sys.argv[1])), indent=2))
