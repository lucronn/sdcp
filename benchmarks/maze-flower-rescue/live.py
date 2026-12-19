"""Follow the receipted floor-49 turn through the next pictured resource or stairs."""

from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-next-floor"))
from compare import action, read_game
from verify import accepted, counters, read_picture

REFERENCE = HERE.parent / "maze-flower-response/july-control"


def original_event(row, pictures, fallback=None):
    digest = row["image_sha256"]
    photo = pictures / (digest + ".jpg")
    if not photo.is_file() and fallback is not None:
        photo = fallback
    hud = row["hud"]
    board = row.get("maze_tiles")
    evidence = dict(
        frame=row["frame"],
        seconds=row["seconds"],
        picture=digest,
        hud=hud,
        photo_verified=False,
    )
    if photo.is_file():
        assert sha256(photo.read_bytes()).hexdigest() == digest
        with Image.open(photo) as im:
            assert counters(im.convert("RGB")) == hud
        evidence["photo_verified"] = True
        if board and hud["battery"] > 0:
            cells, original_hud = read_picture(photo)
            assert original_hud == hud and cells.index("@") == board.index("@")
            evidence["player_cell"] = cells.index("@")
            evidence["differing_cells"] = [
                [i, actual, normalized]
                for i, (actual, normalized) in enumerate(zip(cells, board, strict=True))
                if actual != normalized
            ]
    return evidence


def trace(rows, start, photos, plan, selected):
    initial = rows[start]
    source = original_event(
        initial, photos, HERE / "floor-49-junction.jpg" if selected else None
    )
    if source["photo_verified"]:
        assert source.get("differing_cells") == []
    record = dict(
        junction=source,
        first_key=initial["params"]["key"],
        arrows=[],
        events=[],
        meal=None,
        next_floor=None,
        incomplete_hud_frames=[],
    )
    prior = initial
    last = source["hud"]
    end = "game ended before a terminal observation"
    for frame in range(start + 4, max(rows) + 1, 4):
        row = rows.get(frame)
        if row is None or not accepted(row, prior):
            end = "missing observation or acknowledgement"
            break
        if prior["tool"] == "press_key":
            record["arrows"].append([prior["frame"], prior["params"]["key"]])
        prior = row
        hud = row.get("hud")
        if not hud:
            record["incomplete_hud_frames"].append(frame)
            continue
        if hud["floor"] != last["floor"]:
            entry = original_event(row, photos)
            record["next_floor"] = entry
            end = (
                "entered next floor"
                if hud["floor"] == last["floor"] + 1
                else "unexpected floor change"
            )
            break
        if hud["battery"] == 0:
            record["depletion"] = original_event(row, photos)
            end = "depleted"
            break
        if hud["nutrients"] > last["nutrients"] or hud["battery"] > last["battery"]:
            event = original_event(row, photos)
            event["previous_charge"] = last["battery"]
            event["previous_food"] = last["nutrients"]
            if "player_cell" in event:
                event["tile_in_junction_picture"] = initial["maze_tiles"][
                    event["player_cell"]
                ]
            record["events"].append(event)
            if (
                record["meal"] is None
                and hud["nutrients"] > source["hud"]["nutrients"]
                and event["photo_verified"]
            ):
                record["meal"] = event["frame"]
        last = hud
    record["end"] = end
    prefix = 0
    for (_, key), (direction, _, _) in zip(record["arrows"], plan):
        if key != direction:
            break
        prefix += 1
    record["matching_stationary_route_arrows"] = prefix
    next_floor = record["next_floor"] or {}
    arrived = next_floor.get("photo_verified") and next_floor["hud"]["floor"] == 50
    record["verified_local_gain"] = bool(
        source["photo_verified"]
        and record["first_key"] == "ArrowDown"
        and (arrived or record["meal"] is not None)
    )
    return record


def assess(folder, role):
    assert role in ("candidate", "selected")
    ids = json.loads((HERE / "identity.json").read_bytes())
    before, old = read_game(
        REFERENCE, "2026-07-23", ids["selected"], ids["selected_agent"]
    )
    summary, new = read_game(folder, "2026-07-23", ids[role], ids[role + "_agent"])
    assert before["seed"] == summary["seed"] and before["opening"] == summary["opening"]
    source = next(r for r in old if r["frame"] == 7072)
    plan = json.loads((HERE / "results.json").read_bytes())[
        "july_stationary_alternative"
    ]
    by_frame = {r["frame"]: r for r in new}
    matched = 0
    difference = None
    for a, b in zip(old, new):
        if (
            a["frame"] != b["frame"]
            or a["frame"] != 4 * (matched + 1)
            or a["image_sha256"] != b["image_sha256"]
            or action(a) != action(b)
        ):
            difference = dict(
                selected_frame=a["frame"],
                trial_frame=b["frame"],
                same_picture=a["image_sha256"] == b["image_sha256"],
                selected=action(a),
                trial=action(b),
            )
            break
        matched += 1
    turns = []
    for row in new:
        if (
            row["tool"] == "press_key"
            and row.get("hud") == source["hud"]
            and row.get("maze_tiles") == source["maze_tiles"]
        ):
            outcome = trace(
                by_frame,
                row["frame"],
                folder / "pictures",
                plan,
                role == "selected" and row["image_sha256"] == source["image_sha256"],
            )
            outcome["same_junction_jpeg"] = (
                row["image_sha256"] == source["image_sha256"]
            )
            turns.append(outcome)
    return dict(
        notebook=ids[role],
        summary=summary,
        matching_prefix=matched,
        first_difference=difference,
        junctions=turns,
        score_above_selected=summary["peak"] > before["peak"],
        local_gain=any(t["verified_local_gain"] for t in turns),
    )


if __name__ == "__main__":
    print(json.dumps(assess(Path(sys.argv[1]).resolve(), sys.argv[2]), indent=2))
