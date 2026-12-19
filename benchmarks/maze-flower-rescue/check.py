"""Price the selected players' gambles independently and follow each actual outcome."""

from collections import Counter, deque
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import ARROWS, accepted, available, first_moves, read_picture


@lru_cache(maxsize=256)
def moves(layout, charge):
    return first_moves(layout, charge)


def result(rows, first):
    frame = first["frame"]
    prior = first
    for f in range(frame + 4, 12000, 4):
        r = rows.get(f)
        if r is None or not r.get("hud") or not accepted(r, prior):
            return "unknown", f
        hud = r["hud"]
        if hud["battery"] == 0:
            return "depletion", f
        if hud["floor"] > first["hud"]["floor"]:
            return "stairs", f
        if hud["nutrients"] > first["hud"]["nutrients"]:
            return "food", f
        if hud["battery"] > prior["hud"]["battery"]:
            return "recharge", f
        prior = r
    return "game ended", prior["frame"]


def scan(folder, identity):
    with gzip.open(folder / "run.json.gz") as stream:
        game = json.load(stream)
    assert game["served"] == game["practice"]["notebook_sha256"] == identity
    rows = {r["frame"]: r for r in game["turns"]}
    events = []
    for r in rows.values():
        key = r["params"].get("key")
        layout, hud = r.get("maze_tiles"), r.get("hud") or {}
        if key not in ARROWS or not layout or not 0 < hud["battery"] <= 24:
            continue
        player = layout.index("@")
        options = {
            k: cell
            for k, d in ARROWS.items()
            if 0 <= (cell := player + d) < 600 and abs(cell % 30 - player % 30) <= 1
        }
        dest = options.get(key)
        if (
            dest is None
            or layout[dest] not in ".#"
            or any(layout[cell] == "f" for cell in options.values())
        ):
            continue
        ground = layout.replace("f", ".")
        charge = hud["battery"]
        choices = moves(ground, charge)
        best = max(choices.values(), default=-1)
        if best <= 0:
            continue
        after = (
            available(ground, charge - 1)
            if layout[dest] == "#" and charge > 1
            else choices.get(key, -1)
        )
        if after > 0:
            continue
        end, last = result(rows, r)
        events.append(
            dict(
                frame=r["frame"],
                picture=r["image_sha256"],
                hud=hud,
                key=key,
                exit_charge_by_arrow=choices,
                current_best=best,
                after=after,
                outcome=end,
                outcome_frame=last,
            )
        )
    return events, rows


def stationary_route(layout, charge, start_key):
    """Keep an actual route witnessing the independently computed exit charge."""
    start = layout.index("@")
    batteries = {
        cell: 1 << i
        for i, cell in enumerate(j for j, t in enumerate(layout) if t == "b")
    }
    pending = deque([(start, 0, charge, ())])
    reached = {}
    best = None
    while pending:
        player, used, energy, path = pending.popleft()
        for key, step in ARROWS.items():
            if not path and key != start_key:
                continue
            dest = player + step
            if (
                not 0 <= dest < 600
                or abs(player % 30 - dest % 30) > 1
                or layout[dest] == "#"
            ):
                continue
            bit = batteries.get(dest, 0)
            after = min(49, energy + 5) if bit and not bit & used else energy - 1
            new_path = path + ((key, dest, after),)
            if layout[dest] == ">":
                if (
                    best is None
                    or after > best[-1][-1]
                    or after == best[-1][-1]
                    and len(new_path) < len(best)
                ):
                    best = new_path
                continue
            state = (dest, used | bit)
            if after > 0 and after > reached.get(state, -1):
                reached[state] = after
                pending.append((dest, used | bit, after, new_path))
    return best


def check():
    identity = json.loads(
        (HERE.parent / "maze-next-refill/identity.json").read_bytes()
    )["selected"]
    selected = HERE.parent / "maze-next-floor"
    july = HERE.parent / "maze-flower-response/july-control"
    dates = {
        "april": selected / "april-control-repeat",
        "september": selected / "september-control-repeat",
        "july": july,
    }
    events = {}
    for name, folder in dates.items():
        events[name], rows = scan(folder, identity)
        if name == "july":
            july_rows = rows
    peak = july_rows[7064]
    photo = july / "pictures" / (peak["image_sha256"] + ".jpg")
    assert sha256(photo.read_bytes()).hexdigest() == peak["image_sha256"]
    assert read_picture(photo) == (peak["maze_tiles"], peak["hud"])
    first = july_rows[7072]
    junction = HERE / "floor-49-junction.jpg"
    assert sha256(junction.read_bytes()).hexdigest() == first["image_sha256"]
    assert read_picture(junction) == (first["maze_tiles"], first["hud"])
    for f in range(7068, 7132, 4):
        assert accepted(july_rows[f], july_rows[f - 4])
    assert peak["params"] == {"key": "ArrowUp"} and first["params"] == {
        "key": "ArrowLeft"
    }
    assert peak["maze_tiles"].index("@") - 30 == first["maze_tiles"].index("@")
    static = str.maketrans({"@": ".", "f": "."})
    opening_ground = peak["maze_tiles"].translate(static)
    junction_ground = first["maze_tiles"].translate(static)
    differences = [
        i for i, (a, b) in enumerate(zip(opening_ground, junction_ground)) if a != b
    ]
    [case] = [r for r in events["july"] if r["frame"] == first["frame"]]
    [alternative] = [k for k, v in case["exit_charge_by_arrow"].items() if v > 0]
    path = stationary_route(first["maze_tiles"], first["hud"]["battery"], alternative)
    assert path[-1][-1] == case["current_best"] and case["outcome"] == "depletion"
    assert all(opening_ground[cell] == junction_ground[cell] for _, cell, _ in path)
    start = first["maze_tiles"].index("@")
    earlier_terrain = opening_ground[:start] + "@" + opening_ground[start + 1 :]
    assert moves(earlier_terrain, first["hud"]["battery"])[alternative] == path[-1][-1]
    trace = json.loads((HERE / "selected-trace.json").read_bytes())
    assert (
        trace["replay"]["matched"] == len(july_rows)
        and trace["replay"]["first_changed"] is None
    )
    [rescue] = [
        x
        for x in trace["stages"]
        if x["frame"] == first["frame"] and x["stage"] == "rescue"
    ]
    assert rescue["value"] == case["key"] and rescue["minimum"] == 0.55
    return dict(
        events=events,
        observed_outcomes=dict(
            Counter(r["outcome"] for rs in events.values() for r in rs)
        ),
        initial_peak_picture=peak["image_sha256"],
        junction_picture=first["image_sha256"],
        opening_terrain_changes=differences,
        july_stationary_alternative=path,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
