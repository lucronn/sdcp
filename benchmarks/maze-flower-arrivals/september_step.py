"""Compare the same flower on two ordinary visits and two later interception attempts."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
from evaluate import arrived, window
from verify import read_picture

HERE = Path(__file__).resolve().parent


def adjacent(a, b):
    return abs(a % 30 - b % 30) + abs(a // 30 - b // 30) == 1


def verify():
    root = HERE / "september"
    with gzip.open(root / "run.json.gz") as stream:
        rows = {r["frame"]: r for r in json.load(stream)["turns"]}
    events = json.loads((root / "arrivals.json").read_bytes())
    changes = [e for e in events if e["kind"] == "choice"]
    change, repeat = changes
    assert all(
        change[k] == repeat[k]
        for k in (
            "witnesses",
            "ordinary",
            "key",
            "tile",
            "floor",
            "food",
            "charge",
            "reserve",
        )
    )
    for choice in changes:
        (trace,) = [
            r
            for r in events
            if r["kind"] == "live_dispatch"
            and r["frame"] == choice["frame"]
            and r["identity"]["ordinary"] == choice["ordinary"]
        ]
        assert trace["delivered_request"] == choice["key"]
        assert trace["stages"]["flower"] == dict(
            proposed=choice["ordinary"], issued=choice["key"], reserve=choice["reserve"]
        )
    target = change["tile"]
    visits = []
    common = None
    for frame in (*change["witnesses"], change["frame"], repeat["frame"]):
        ident, origin = arrived(rows, frame)
        if common is None:
            common = ident
        assert ident == common
        a, hold, b = window(rows, frame, 0, 8)
        assert hold["tool"] == "skip" and hold["maze_tiles"] == a["maze_tiles"]
        for row in (a, b):
            digest = row["image_sha256"]
            path = root / "pictures" / (digest + ".jpg")
            assert sha256(path.read_bytes()).hexdigest() == digest
            assert read_picture(path) == (row["maze_tiles"], row["hud"])
        before = [i for i, c in enumerate(a["maze_tiles"]) if c == "f"]
        after = [i for i, c in enumerate(b["maze_tiles"]) if c == "f"]
        (source,) = [i for i in before if adjacent(i, target)]
        (landing,) = [i for i in after if adjacent(source, i)]
        assert all(not adjacent(other, landing) for other in before if other != source)
        assert a["maze_tiles"][target] == "."
        visits.append(
            dict(
                frame=frame,
                player_before=origin,
                player_after=b["maze_tiles"].index("@"),
                key=a["params"]["key"],
                flower_before=source,
                flower_after=landing,
                charge=[a["hud"]["battery"], b["hud"]["battery"]],
                nutrients=[a["hud"]["nutrients"], b["hud"]["nutrients"]],
                source_jpeg=a["image_sha256"],
                outcome_jpeg=b["image_sha256"],
            )
        )
    a, b, c, d = visits
    assert a["flower_before"] == b["flower_before"] == c["flower_before"] == 303
    assert a["flower_after"] == b["flower_after"] == c["player_after"] == target == 273
    assert (
        c["flower_after"] == 333
        and c["nutrients"] == [7, 7]
        and c["charge"] == [40, 39]
    )
    assert all(
        d[k] == c[k]
        for k in (
            "player_before",
            "player_after",
            "key",
            "flower_before",
            "flower_after",
            "charge",
            "nutrients",
        )
    )
    return dict(
        witnesses=change["witnesses"],
        changed_frame=change["frame"],
        repeated_frame=repeat["frame"],
        visits=visits,
        proposed=change["ordinary"],
        issued=change["key"],
        target=target,
        caught=False,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
