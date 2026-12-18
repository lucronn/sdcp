"""Compare the cost of two pictured flower detours on the selected April board."""

import gzip
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
APRIL = HERE.parent / "maze-reserves/current-april"
sys.path.insert(0, str(APRIL))
from verify import accepted, read_picture, walking_distances


def study():
    original = json.loads(gzip.decompress((APRIL / "run.json.gz").read_bytes()))[
        "turns"
    ]
    rows = {r["frame"]: r for r in original}
    cases = []
    for frame, folder in (
        (3016, HERE / "april-trial/pictures"),
        (3708, APRIL / "route"),
    ):
        source = rows[frame]
        jpg = folder / (source["image_sha256"] + ".jpg")
        assert sha256(jpg.read_bytes()).hexdigest() == source["image_sha256"]
        board, hud = read_picture(jpg)
        assert hud == source["hud"] and board == source["maze_tiles"]
        direct = walking_distances(board)["stairs"]
        base = board.replace("f", ".")
        routes = []
        for i, tile in enumerate(board):
            if tile != "f":
                continue
            only = base[:i] + "f" + base[i + 1 :]
            to_flower = walking_distances(only)["flower"]
            terrain = base.replace("@", ".")
            to_exit = walking_distances(terrain[:i] + "@" + terrain[i + 1 :])["stairs"]
            if to_flower is not None and to_exit is not None:
                routes.append(to_flower + to_exit)
        until = next(
            r["frame"]
            for r in original
            if r["frame"] > frame
            and r.get("maze_tiles")
            and r.get("hud", {}).get("floor") == hud["floor"] + 1
        )
        delivered = [rows[f] for f in range(frame, until + 1, 4)]
        assert all(accepted(r, p) for p, r in zip(delivered, delivered[1:]))
        balances = [r["hud"] for r in delivered]
        changes = Counter(
            (end["battery"] - start["battery"], end["nutrients"] - start["nutrients"])
            for start, end in zip(balances, balances[1:])
        )
        assert set(changes) <= {(0, 0), (-1, 0), (10, 1)} and changes[(10, 1)] == 1
        paid_steps = changes[(-1, 0)] + changes[(10, 1)]
        endpoint = balances[-1]
        direct_charge = hud["battery"] - direct
        assert endpoint["battery"] == hud["battery"] + 11 - paid_steps
        cases.append(
            dict(
                frame=frame,
                scene=source["image_sha256"],
                floor=hud["floor"],
                start_charge=hud["battery"],
                stairs_distance=direct,
                shortest_detour_via_a_pictured_flower=min(routes) - direct,
                actual_steps=paid_steps,
                actual_extra_steps=paid_steps - direct,
                flower_collections=changes[(10, 1)],
                next_room_frame=until,
                charge_at_next_room=endpoint["battery"],
                charge_on_direct_walk=direct_charge,
                difference=endpoint["battery"] - direct_charge,
            )
        )
    return cases


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
