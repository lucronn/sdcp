"""Read the last two July room openings and price their stationary refill and exit routes."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import accepted, available, counters, minimum, read_picture, walking_distances


def measure():
    source = HERE / "mac-july"
    doc = json.loads(gzip.decompress((source / "run.json.gz").read_bytes()))
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert doc["served"] == doc["practice"]["notebook_sha256"] == ids["candidate"]
    attempts = doc["attempts"]
    attempt = max(attempts, key=lambda a: a["peak"]["score"])
    end = attempt["depletion"]["frame"]
    rows = {r["frame"]: r for r in doc["turns"] if attempt["first_observed_frame"] <= r["frame"] <= end}
    peak = attempt["peak"]
    assert peak["frame"] in rows and peak["floor"] * peak["nutrients"] == peak["score"]

    def original(row):
        payload = source / "pictures" / (row["image_sha256"] + ".jpg")
        assert sha256(payload.read_bytes()).hexdigest() == row["image_sha256"]
        return payload

    openings = []
    for floor in (peak["floor"]-1, peak["floor"]):
        row = next(r for r in rows.values() if (r.get("hud") or {}).get("floor") == floor)
        frame = row["frame"]
        previous = rows[frame-4]
        assert previous["hud"]["floor"] == floor-1 and accepted(row, previous)
        cells, hud = read_picture(original(row))
        assert (cells, hud) == (row["maze_tiles"], row["hud"])
        ground = cells.replace("f", ".")
        required = minimum(ground)
        assert required and available(ground,required-1) <= 0 < available(ground,required)
        openings.append(dict(floor=floor, frame=frame, picture=row["image_sha256"],
                             charge=hud["battery"], food=hud["nutrients"],
                             nearest_pictured=walking_distances(cells),
                             best_stationary_exit_charge=available(ground,hud["battery"]),
                             minimum_charge_for_positive_stationary_exit=required))
    last = openings[-1]
    controls = []
    for f in range(last["frame"], end, 4):
        row, after = rows[f], rows[f+4]
        assert accepted(after, row)
        if row["tool"] == "press_key":
            controls.append(dict(frame=f, key=row["params"]["key"], charge=row["hud"]["battery"]))
    final = rows[end]
    with Image.open(original(final)) as im:
        assert counters(im.convert("RGB")) == final["hud"]
    assert final["hud"]["floor"] == last["floor"] and final["hud"]["nutrients"] == last["food"]
    assert final["hud"]["battery"] == 0
    return dict(openings=openings, final_room_keys=controls, final_frame=end, final_hud=final["hud"],
                final_picture=final["image_sha256"])


if __name__ == "__main__":
    print(json.dumps(measure(),indent=2))
