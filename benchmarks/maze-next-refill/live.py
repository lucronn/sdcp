"""Check a retry from its actual arrows, floor readings and retained original game pictures."""

from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
archive = HERE.parent
sys.path[:0] = [
    str(archive / "maze-battery-distance"),
    str(archive / "maze-next-floor"),
]
from course import action, read_game, read_picture
from routes import accepted, neighbors
from maze_pixels import counters, walking_distances


def evidence(folder, row):
    p = folder / "pictures" / (row["image_sha256"] + ".jpg")
    if not p.is_file():
        return None
    data = p.read_bytes()
    assert sha256(data).hexdigest() == row["image_sha256"]
    if row["hud"]["battery"] == 0:
        with Image.open(p) as picture:
            cells, hud = None, counters(picture.convert("RGB"))
    else:
        cells, hud = read_picture(p)
    assert hud == row["hud"]
    return cells, hud


def battery_costs(cells, pos):
    """Count moves to a pictured battery after each traversable first step."""
    reachable = {}
    for key, nxt in neighbors(pos):
        if cells[nxt] in "#>":
            continue
        if cells[nxt] == "b":
            reachable[key] = 1
            continue
        board = list(cells)
        board[pos], board[nxt] = ".", "@"
        steps = walking_distances("".join(board))["battery"]
        if steps is not None:
            reachable[key] = 1 + steps
    return reachable


def run_trace(folder, rows, start, source, successor):
    first = rows[start]
    baseline = first["hud"]
    record = dict(
        frame=start,
        seconds=first["seconds"],
        first_key=first["params"],
        picture=first["image_sha256"],
        hud=baseline,
        arrows=[],
        entries=[],
        approach=[],
    )
    seen = evidence(folder, first)
    record["opening_photo_verified"] = (
        seen is not None and seen[0] == source["maze_tiles"]
    )
    prior = first
    arrival = None
    batteries = {i for i, t in enumerate(successor) if t == "b"}
    first_retained_pickup = None
    lowest = None
    for f in range(start + 4, max(rows) + 1, 4):
        r = rows.get(f)
        if r is None or not accepted(r, prior) or not r.get("hud"):
            record.update(end="gap in observations or action receipts", end_frame=f)
            break
        if prior["tool"] == "press_key":
            record["arrows"].append([prior["frame"], prior["params"].get("key")])
        hud = r["hud"]
        if hud["battery"] == 0:
            record.update(
                end="depleted",
                end_frame=f,
                end_hud=hud,
                end_picture=r["image_sha256"],
                end_photo_verified=evidence(folder, r) is not None,
            )
            break
        if hud["floor"] not in (8, 9, 10):
            record.update(end="unexpected floor", end_frame=f)
            break
        if hud["floor"] != prior["hud"]["floor"]:
            photo = evidence(folder, r)
            entry = dict(
                frame=f,
                hud=hud,
                picture=r["image_sha256"],
                photo_verified=photo is not None,
                matches_remembered_board=photo is not None and photo[0] == successor,
            )
            record["entries"].append(entry)
            if hud["floor"] == 9:
                arrival = entry
                lowest = hud["battery"]
            elif hud["floor"] == 10:
                record.update(end="reached floor ten", end_frame=f)
                break
        if hud["floor"] == 9 and arrival is not None and first_retained_pickup is None:
            lowest = min(hud["battery"], lowest)
            cells = r.get("maze_tiles")
            if cells and cells.count("@") == 1 and r["tool"] == "press_key":
                photo = evidence(folder, r)
                if photo is not None:
                    assert photo[0] == cells
                    pos = cells.index("@")
                    record["approach"].append(
                        dict(
                            frame=f,
                            picture=r["image_sha256"],
                            cell=pos,
                            key=r["params"]["key"],
                            charge=hud["battery"],
                            moves_to_battery_by_key=battery_costs(cells, pos),
                        )
                    )
            if (
                cells
                and cells.count("@") == 1
                and cells.index("@") in batteries
                and hud["battery"] > lowest
            ):
                photo = evidence(folder, r)
                if (
                    photo
                    and photo[0].count("@") == 1
                    and photo[0].index("@") in batteries
                ):
                    cell = photo[0].index("@")
                    entry_picture = folder / "pictures" / (arrival["picture"] + ".jpg")
                    if (
                        arrival["photo_verified"]
                        and read_picture(entry_picture)[0][cell] == "b"
                    ):
                        first_retained_pickup = dict(
                            frame=f,
                            hud=hud,
                            cell=cell,
                            picture=r["image_sha256"],
                            lowest_charge_before=lowest,
                        )
        prior = r
    else:
        record.update(end="game ended", end_frame=max(rows))
    record["refill"] = first_retained_pickup
    reached_ten = any(
        v["hud"]["floor"] == 10 and v["photo_verified"] for v in record["entries"]
    )
    record["passed"] = bool(
        record["opening_photo_verified"]
        and record["first_key"] == {"key": "ArrowDown"}
        and arrival
        and arrival["matches_remembered_board"]
        and arrival["hud"]["battery"] >= 3
        and (first_retained_pickup or reached_ten)
    )
    return record


def assess(folder, identity):
    ids = json.loads((archive / "maze-next-refill/identity.json").read_bytes())
    selected = archive / "maze-flower-response/july-control"
    reference, baseline = read_game(
        selected, "2026-07-23", ids["selected"], ids["selected_agent"]
    )
    checked, trial = read_game(
        folder, "2026-07-23", ids[identity], ids[identity + "_agent"]
    )
    assert (
        checked["seed"] == reference["seed"]
        and checked["opening"] == reference["opening"]
    )
    clean = {r["frame"]: r for r in baseline}
    observed = {r["frame"]: r for r in trial}
    matched = 0
    prefix = None
    for before, after in zip(baseline, trial):
        same_frame = before["frame"] == after["frame"] == 4 * (matched + 1)
        same_picture = before["image_sha256"] == after["image_sha256"]
        if not (same_frame and same_picture and action(before) == action(after)):
            prefix = dict(
                selected_frame=before["frame"],
                trial_frame=after["frame"],
                same_frame=same_frame,
                same_picture=same_picture,
                selected=action(before),
                trial=action(after),
            )
            break
        matched += 1
    traces = []
    for frame in (8936, 11176):
        src = clean[frame]
        for row in trial:
            if (
                row["tool"] == "press_key"
                and row.get("hud") == src["hud"]
                and row.get("maze_tiles") == src["maze_tiles"]
            ):
                trace = run_trace(
                    folder, observed, row["frame"], src, clean[1276]["maze_tiles"]
                )
                trace["registered_frame"] = frame
                trace["matches_selected_jpeg"] = (
                    row["image_sha256"] == src["image_sha256"]
                )
                traces.append(trace)
    return dict(
        compared_notebook=ids[identity],
        peak=checked["peak"],
        steps=checked["steps"],
        missing=checked["missing"],
        errors=checked["errors"],
        prefix_matching=matched,
        prefix_end=prefix,
        traces=traces,
    )


if __name__ == "__main__":
    print(json.dumps(assess(Path(sys.argv[1]).resolve(), sys.argv[2]), indent=2))
