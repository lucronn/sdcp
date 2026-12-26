"""Reconstruct each already-issued two-arrow sequence from the original ten-minute game."""

import argparse
import sys
from copy import copy
from hashlib import file_digest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
FULL = HERE.parent / "ten-minutes"
sys.path.insert(0, str(FULL))
from audit import ledger, read, save
from camera_stream import frames


def check(role, installed, kit, game):
    sys.path[:0] = [str(installed), str(kit)]
    from agent import DungeonNavigator, DungeonReadings, dungeon_flower_pair
    from practice_maze_picture import MazePictureReader

    pins = read(HERE / ("release.json" if role == "parent" else "package.json"))
    with (installed / "agent.py").open("rb") as source:
        assert file_digest(source, "sha256").hexdigest() == pins["agent"]
    archive = game / "decisions.zst"
    with archive.open("rb") as packed:
        assert (
            file_digest(packed, "sha256").hexdigest()
            == read(FULL / "archives.json")["trial-decisions.zst"]["sha256"]
        )
    events = {e["start"]: e for e in read(FULL / "records/trial/pairs.json")}
    last = max(e["closed"] for e in events.values())
    terrain = DungeonReadings()
    reader = MazePictureReader(terrain)
    outcomes = []
    active = None
    for row, jpeg in frames(archive, ledger(game)):
        frame = row["frame"]
        if frame > last:
            continue
        receipt = row["previous"]
        hud, (cells, scene_hud) = reader.read(jpeg)
        cells = terrain.terrain.resolve(
            terrain.terrain_view, cells, scene_hud, frame, row["grid_frames"], receipt
        )
        if frame not in events and active is None:
            continue
        assert hud == scene_hud == row["hud"] and "".join(cells) == row["maze_tiles"]
        obs = SimpleNamespace(
            frame=frame,
            elapsed_s=row["seconds"],
            image=jpeg,
            last_action=receipt,
            info={
                "fps": 20,
                "grid_frames": 4,
                "width": 1600,
                "height": 1000,
                "remaining_s": 600 - row["seconds"],
            },
        )
        if frame in events:
            assert active is None
            middle = None
            event = events[frame]
            state = (hud["floor"], cells.index("@"), hud["nutrients"], hud["battery"])
            nav = DungeonNavigator()
            nav.corridor = dungeon_flower_pair(obs, cells, state, row["key"])
            assert nav.corridor is not None and nav.corridor.second_key == event["second"]
            assert (nav.corridor.middle, nav.corridor.end) == (event["middle"], event["end"])
            active = {"start": frame, "second": event["second"], "pictures": [row["image_sha256"]]}
            continue
        active["pictures"].append(row["image_sha256"])
        if frame == event["closed"]:
            assert middle is not None
            middle_image, middle_cells, middle_hud, middle_receipt = middle
            controls = (
                ("previous_picture", middle_image, middle_cells, middle_hud, receipt),
                ("previous_receipt", jpeg, cells, hud, middle_receipt),
            )
            for name, image, board, counters, ack in controls:
                other = copy(nav)
                other.corridor = copy(nav.corridor)
                altered = SimpleNamespace(**(vars(obs) | {"image": image, "last_action": ack}))
                assert (
                    other.flower_action(altered, board, counters) == "skip" and other.corridor_retry > frame
                )
                active[name + "_rejected"] = True
        action = nav.flower_action(obs, cells, hud)
        if frame == event["sent"]:
            assert action == event["second"]
            nav.last_move = row["seconds"]
        elif frame == event["middle_seen"]:
            assert action == "skip" and nav.corridor.saw_middle
            middle = jpeg, cells.copy(), hud.copy(), receipt.copy()
        else:
            assert frame == event["closed"] and nav.corridor is None and action in (None, "skip")
            released = action is None
            if role == "parent":
                assert released == (event["outcome"] in ("walk", "harvest"))
            active.update(
                closed=frame,
                accepted=released,
                player=cells.index("@"),
                hud=hud,
                previous_outcome=event["outcome"],
                pickup_already_counted=nav.harvest_order is not None,
            )
            outcomes.append(active)
            active = None
    assert len(outcomes) == len(events) and active is None
    return {"agent": pins["agent"], "outcomes": outcomes, "accepted": sum(e["accepted"] for e in outcomes)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("parent", "trial"))
    for name in ("installed", "kit", "game", "output"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    result = check(args.role, args.installed, args.kit, args.game)
    save(args.output, result)
    print(args.role, result["accepted"], "of", len(result["outcomes"]))
