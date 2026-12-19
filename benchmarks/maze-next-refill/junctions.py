"""Price the two July arrows from the pictured room and its earlier observed successor."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-battery-distance"))
from first_refill import first_reward
from routes import accepted, best_exit
from verify import minimum, available, read_picture


def check():
    folder = HERE.parent / "maze-flower-response/july-control"
    game = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert game["served"] == game["practice"]["notebook_sha256"] == ids["selected"]
    rows = {r["frame"]: r for r in game["turns"]}
    origins = (1116, 8912, 11144)
    for frame in (*origins, 1276, 11280):
        assert rows[frame - 4]["hud"]["floor"] + 1 == rows[frame]["hud"]["floor"]
        assert accepted(rows[frame], rows[frame - 4])
    assert all(accepted(rows[f], rows[f - 4]) for f in range(1116 + 4, 1276 + 1, 4))
    source = rows[1116]["maze_tiles"]
    successor = rows[1276]["maze_tiles"]
    assert all(rows[f]["maze_tiles"] == source for f in origins)
    assert successor == rows[11280]["maze_tiles"]
    price = first_reward(successor)
    minimum_charge = minimum(successor)
    assert price["earliest_event"] == minimum_charge
    cases = []
    for opening, frame in zip(origins[1:], (8936, 11176)):
        row = rows[frame]
        assert row["params"] == {"key": "ArrowUp"} and accepted(rows[frame + 4], row)
        possible = {}
        for key in ("ArrowUp", "ArrowDown"):
            balance, moves = best_exit(row["maze_tiles"], row["hud"]["battery"], key)
            possible[key] = dict(
                exit_charge=balance,
                moves=moves,
                next_floor_exit_if_delivered=available(successor, balance),
            )
        result = []
        for f in range(frame + 4, frame + 401, 4):
            r = rows[f]
            assert accepted(r, rows[f - 4])
            hud = r.get("hud") or {}
            if hud.get("floor") == 9 and not result:
                result.append(dict(frame=f, hud=hud, picture=r["image_sha256"]))
            if hud.get("battery") == 0:
                result.append(dict(frame=f, hud=hud, picture=r["image_sha256"]))
                break
        cases.append(
            dict(
                room_entry=opening,
                frame=frame,
                source=row["image_sha256"],
                hud=row["hud"],
                prices=possible,
                observed=result,
            )
        )
    first = json.loads((HERE / "mac-first.json").read_bytes())
    assert first == json.loads((HERE / "linux-first.json").read_bytes())
    assert (
        first["july"]["first_changed"] == cases[0]["frame"]
        and first["july"]["picture"] == cases[0]["source"]
    )
    assert first["july"]["replayed"] == ["press_key", {"key": "ArrowDown"}]
    photo = folder / "pictures" / (rows[11280]["image_sha256"] + ".jpg")
    assert sha256(photo.read_bytes()).hexdigest() == rows[11280]["image_sha256"]
    assert read_picture(photo) == (successor, rows[11280]["hud"])
    return dict(
        source_entry=1116,
        successor_entry=1276,
        source_layout=sha256(source.encode()).hexdigest(),
        successor_layout=sha256(successor.encode()).hexdigest(),
        first_reward=price,
        stationary_minimum=minimum_charge,
        cases=cases,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
