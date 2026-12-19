"""Separate the missed interception from the later acknowledged harvest on the same floor."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "maze-flower-arrivals"
sys.path.insert(0, str(PARENT))
from evaluate import arrived, window
from verify import ARROWS, read_picture


def load(folder):
    with gzip.open(folder / "april/run.json.gz") as stream:
        data = json.load(stream)
    return data, {row["frame"]:row for row in data["turns"]}


def verify():
    game, turns = load(HERE)
    parent, original = load(PARENT)
    events = json.loads((HERE / "april/arrivals.json").read_bytes())
    choice, = [row for row in events if row["kind"] == "choice"]
    event, = [row for row in events if row["kind"] == "reserve_step"]
    frame = choice["frame"]
    assert (frame, choice["ordinary"], choice["key"]) == (8760, "ArrowUp", "ArrowRight")
    assert (event["ordinary_exit"], event["miss_exit"], event["conditional_exit"], event["reserve"]) == (31,29,39,31)
    assert turns[frame]["image_sha256"] == original[frame]["image_sha256"]
    for at in range(4, frame, 4):
        a, b = turns[at], original[at]
        assert (a["image_sha256"],a["tool"],a["params"]) == (b["image_sha256"],b["tool"],b["params"])
    identity = arrived(turns,frame)
    visits = []
    def photo(row):
        digest = row["image_sha256"]
        file = HERE / "april/pictures" / (digest + ".jpg")
        assert sha256(file.read_bytes()).hexdigest() == digest
        assert read_picture(file) == (row["maze_tiles"], row["hud"])
        return digest
    for at in (*choice["witnesses"],frame):
        assert arrived(turns,at) == identity
        a, hold, b = window(turns, at, 0, 8)
        assert hold["tool"] == "skip" and a["params"]["key"] in ARROWS
        assert a["maze_tiles"][369] == "f" and a["maze_tiles"][368] == "."
        flowers = [i for i, c in enumerate(b["maze_tiles"]) if c == "f" and i in (368, 370, 339, 399)]
        target, = flowers
        visits.append(dict(frame=at,key=a["params"]["key"],player=b["maze_tiles"].index("@"),
                           flower=target,source=photo(a),outcome=photo(b)))
    assert [(r["key"],r["player"],r["flower"]) for r in visits] == [
        ("ArrowUp",337,368),("ArrowUp",337,368),("ArrowRight",368,399)]
    sequence = window(turns,frame,0,36)
    for row in sequence:
        photo(row)
    assert [r["params"].get("key") for r in sequence] == [
        "ArrowRight",None,"ArrowDown",None,"ArrowDown",None,"ArrowRight",None,"ArrowUp",None]
    before, arrived_at, issued, credited, vanished = [turns[frame + i] for i in (0,8,24,32,36)]
    assert before["hud"]["nutrients"] == arrived_at["hud"]["nutrients"] == issued["hud"]["nutrients"] == 16
    assert (before["hud"]["battery"], arrived_at["hud"]["battery"]) == (33,32)
    assert issued["maze_tiles"].index("@") == credited["maze_tiles"].index("@") == 398
    assert issued["maze_tiles"][399] == credited["maze_tiles"][399] == "f" and vanished["maze_tiles"][399] == "."
    assert (issued["hud"]["battery"],credited["hud"]["battery"],credited["hud"]["nutrients"]) == (30,40,17)

    crossing = []
    for table in (original, turns):
        first = next(r for at,r in table.items() if at > frame and (r.get("hud") or {}).get("floor") == 12)
        crossing.append({k:first["hud"][k] for k in ("battery","nutrients","floor","score")} |
                        {"frame":first["frame"], "seconds": first["seconds"]})
    assert (crossing[0]["battery"],crossing[1]["battery"]) == (31,36)
    assert (crossing[1]["frame"] - crossing[0]["frame"]) / 20 == 2.4
    photo(turns[crossing[1]["frame"]])
    peaks = [data["practice"]["practice_score"]["picture"] for data in (parent,game)]
    assert peaks[0]["score"] == peaks[1]["score"] == 320
    assert peaks[0]["frame"] - peaks[1]["frame"] == 16
    return dict(matching_previous_decisions=(frame-4)//4, visits=visits, missed_at=frame,
                later_harvest=dict(issued=issued["frame"], observed=credited["frame"],
                    seconds_after_first_arrow=(credited["frame"]-frame)/20,
                    nutrients=[16,17],charge=[30,40]), floor_twelve_first_hud=crossing,
                full_game_peak=320, peak_seconds=[p["seconds"] for p in peaks])


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2))
