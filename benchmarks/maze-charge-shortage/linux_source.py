"""Compare the six live Linux observations with the earlier source for the April flower forecast."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import accepted, read_picture


def check():
    raw = json.loads((HERE / "linux-source/window.json").read_bytes())
    assert (
        raw["notebook"]
        == json.loads((HERE / "identity.json").read_bytes())["candidate"]
    )
    with gzip.open(HERE / "april/run.json.gz") as f:
        mac = {r["frame"]: r for r in json.load(f)["turns"]}
    rows = raw["rows"]
    assert [r["frame"] for r in rows] == list(range(1596, 1617, 4))
    assert all(accepted(r, q) for q, r in zip(rows, rows[1:]))
    for r in rows:
        m = mac[r["frame"]]
        assert all(
            r[k] == m[k] for k in ("tool", "params", "maze_tiles", "hud", "grid_frames")
        )
    pics = []
    for f in (1604, 1612):
        r = next(q for q in rows if q["frame"] == f)
        image = HERE / f"linux-source/decision-{f}.jpg"
        assert sha256(image.read_bytes()).hexdigest() == r["image_sha256"]
        board, hud = read_picture(image)
        assert (board, hud) == (r["maze_tiles"], r["hud"])
        pics.append(
            dict(
                frame=f,
                player=board.index("@"),
                flower_cells=[i for i, c in enumerate(board) if c == "f"],
                hud=hud,
            )
        )
    assert pics[0]["player"] == 367 and pics[1]["player"] == 337
    assert 369 in pics[0]["flower_cells"] and 368 in pics[1]["flower_cells"]
    return dict(
        frames=[r["frame"] for r in rows],
        matched_boards=len(rows),
        matched_controls=len(rows),
        identical_jpegs=sum(
            r["image_sha256"] == mac[r["frame"]]["image_sha256"] for r in rows
        ),
        original_pictures=pics,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
