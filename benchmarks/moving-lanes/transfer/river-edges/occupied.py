"""Count visible bridge silhouettes independently of the active frog's route."""

from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "multiple-frogs"))
from score import bay_bounds
from transfer_score import decode, marks


def changes(game):
    packets = json.loads((game / "pictures.json").read_bytes())
    frames = {round(time * 20): key for packet in packets for time, key in packet["recent"]}
    directory = game / "pictures"
    bounds = bay_bounds((directory / (frames[min(frames)] + ".jpg")).read_bytes())
    confirmed = previous = ()
    last_frame = 0
    result = []
    for frame, key in sorted(frames.items()):
        data = (directory / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        mask, _ = decode(data)
        visible = []
        for x, y, _ in marks(mask):
            if abs(y - 34) > 6:
                continue
            visible.extend(i for i, (left, right) in enumerate(bounds, 1) if left <= x < right)
        bays = tuple(sorted(set(visible)))
        if frame == last_frame + 1 and bays == previous and bays != confirmed:
            confirmed = bays
            result.append({"frame": frame, "seconds": frame / 20, "bays": list(bays), "jpeg": key})
        last_frame, previous = frame, bays
    return result


if __name__ == "__main__":
    print(json.dumps(changes(Path(sys.argv[1])), indent=2))
