"""Follow the only reachable rescue flower using the original pictures and paid action."""

from collections import deque
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

from live import HERE, accepted, read_picture

OFFSETS = {"ArrowLeft": -1, "ArrowRight": 1, "ArrowDown": 30, "ArrowUp": -30}


def distance(left, right):
    return abs(left % 30 - right % 30) + abs(left // 30 - right // 30)


def rescue_targets(cells, player, charge):
    queue = deque([(player, 0)])
    seen = {player}
    targets = []
    while queue:
        at, steps = queue.popleft()
        if cells[at] == "f":
            targets.append(at)
        if steps == 2 * charge - 1:
            continue
        for offset in OFFSETS.values():
            nxt = at + offset
            if (
                0 <= nxt < len(cells)
                and distance(at, nxt) == 1
                and nxt not in seen
                and cells[nxt] not in "#>"
            ):
                seen.add(nxt)
                queue.append((nxt, steps + 1))
    return targets


def track(rows, pictures, start, meal):
    path = []
    target = None
    first_food = rows[start]["hud"]["nutrients"]
    previous = rows[start]
    aimed = None
    for frame in range(start, meal + 8, 4):
        row = rows[frame]
        if frame != start:
            assert accepted(row, previous)
        previous = row
        photo = pictures / (row["image_sha256"] + ".jpg")
        assert sha256(photo.read_bytes()).hexdigest() == row["image_sha256"]
        cells, hud = read_picture(photo)
        assert hud == row["hud"] and hud["floor"] == 49
        player = cells.index("@")
        flowers = [i for i, cell in enumerate(cells) if cell == "f"]
        options = (
            rescue_targets(cells, player, hud["battery"])
            if target is None
            else [f for f in flowers if distance(f, target) <= 1]
        )
        if frame == meal + 4:
            assert not options and len(flowers) == len(path[-1]["flowers"]) - 1
            target = None
        else:
            assert len(options) == 1
            target = options[0]
        path.append(
            dict(
                frame=frame,
                picture=row["image_sha256"],
                player=player,
                target=target,
                flowers=flowers,
                food=hud["nutrients"],
                charge=hud["battery"],
            )
        )
        if row["tool"] == "press_key" and frame < meal:
            key = row["params"]["key"]
            aimed = dict(
                frame=frame, key=key, cell=player + OFFSETS[key], target=target
            )
        if frame < meal:
            assert hud["nutrients"] == first_food
        else:
            assert hud["nutrients"] == first_food + 1
            assert aimed and aimed["cell"] == aimed["target"]
    return dict(
        start=start,
        harvest_frame=meal,
        harvest_key=aimed,
        disappearance_frame=path[-1]["frame"],
        samples=path,
    )


def main(folder):
    result = json.loads((HERE / "july-live.json").read_bytes())
    crossing = next(
        j for j in result["junctions"] if j["same_junction_jpeg"] and j["meal"]
    )
    with gzip.open(folder / "run.json.gz") as stream:
        rows = {r["frame"]: r for r in json.load(stream)["turns"]}
    return track(
        rows, folder / "pictures", crossing["junction"]["frame"], crossing["meal"]
    )


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()), indent=2))
