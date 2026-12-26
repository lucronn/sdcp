"""Compare clean organizer clocks, late pickups, exit pictures and the first changed arrow."""

import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "qualification"))
from measure import compare_day
from native import TEN_MINUTES, read, save

sys.path.insert(0, str(TEN_MINUTES))
import itertools

from audit import ledger
from camera_stream import frames


def evidence(folder, case, changed):
    from agent import dungeon_routes, dungeon_scene
    from dungeon_movement import pictured_hud

    rows = ledger(folder)
    visible = [r for r in rows if r.get("hud") and r.get("maze_tiles", "").count("@") == 1]
    wanted = {}
    counts = None
    if case == "diagnostic":
        arrival = next((r for r in visible if r["hud"]["floor"] == 14), None)
        finish = next((r for r in visible if r["hud"]["floor"] == 15), None)
        if arrival and finish:
            arrows = [
                r
                for r in rows
                if arrival["frame"] <= r["frame"] < finish["frame"]
                and r.get("key") in ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")
            ]
            counts = len(arrows)
            wanted["floor_14"] = arrival
            wanted["floor_15"] = finish
        if changed:
            for row in visible:
                if changed - 8 <= row["frame"] <= changed + 32 and row.get("key"):
                    wanted["decision_" + str(row["frame"])] = row
    pickups = []
    ascents = []
    for prior, now in itertools.pairwise(visible):
        a, b = prior["hud"], now["hud"]
        if now["frame"] - prior["frame"] != 4:
            continue
        pickup = a["floor"] == b["floor"] and b["nutrients"] == a["nutrients"] + 1
        if case == "pickup" and pickup:
            wanted["last_pickup"] = now
        if now["seconds"] < 115:
            continue
        if pickup:
            index = len(pickups)
            wanted[f"before_pickup_{index}"] = prior
            wanted[f"pickup_{index}"] = now
            pickups.append(now["frame"])
        if b["floor"] == a["floor"] + 1:
            wanted[f"ascent_{len(ascents)}"] = now
            ascents.append(now["frame"])
    interests = {r["frame"] for r in wanted.values()}
    by_frame = {}
    receipts = {r["frame"] - 4: r["previous"] for r in rows}
    for row, raw in frames(folder / "decisions.zst", rows):
        if row["frame"] not in interests:
            continue
        board, _ = dungeon_scene(raw)
        hud = pictured_hud(raw)
        assert sha256(raw).hexdigest() == row["image_sha256"] and hud == row["hud"]
        assert board.count("@") == board.count(">") == 1
        assert board.index("@") == row["maze_tiles"].index("@")
        by_frame[row["frame"]] = dict(
            frame=row["frame"],
            seconds=row["seconds"],
            key=row["key"],
            player=board.index("@"),
            exit=board.index(">"),
            flowers=[i for i, c in enumerate(board) if c == "f"],
            jpeg=row["image_sha256"],
            **hud,
        )
        item = by_frame[row["frame"]]
        if row.get("key") and row["frame"] in receipts:
            ack = receipts[row["frame"]]
            assert ack["ok"] is True and ack["tool"] == row["tool"]
            assert row["frame"] < ack["run_frame"] <= ack["received_frame"] <= row["frame"] + 4
            item["arrow_applied_frame"] = ack["run_frame"]
        if len(item["flowers"]) == 1 and not set(board) - set("#.@bf>"):
            (flower,) = item["flowers"]
            approach = dungeon_routes("".join(board).replace(">", "#"), item["player"])
            exit_routes = dungeon_routes(board, item["exit"])
            if flower in approach and flower in exit_routes:
                item["player_to_flower"] = approach[flower][0]
                item["flower_to_exit"] = exit_routes[flower][0]
    return {
        "arrows_on_floor_14": counts,
        "late_pickups": pickups,
        "late_ascents": ascents,
        "pictures": {name: by_frame[r["frame"]] for name, r in wanted.items()},
    }


def outcomes(records):
    study = read(HERE / "study.json")
    pins = {role: HERE / path for role, path in study["pins"].items()}
    output = {}
    for case in study["days"]:
        pair = compare_day(case, records / case, days=study["days"], pins=pins)
        assert pair["eligible"], f"Unmatched opening or incomplete practice clock: {case}"
        changed = pair["first_different_action"]
        if changed:
            changed["released"] = changed.pop("selected")
        pair["score_change"] = pair.pop("trial_minus_selected")
        for role, side in pair["players"].items():
            side.update(evidence(records / case / role, case, changed["frame"] if changed else None))
        output[case] = pair
    old, new = (output["diagnostic"]["players"][r] for r in ("parent", "trial"))
    a, b = (x["pictures"].get("floor_15") for x in (old, new))
    controls = [output["pickup"]["players"][r] for r in ("parent", "trial")]

    def pickup_then_ascent(side):
        return any(f < g for f in side["late_pickups"] for g in side["late_ascents"])

    criterion = {
        "diagnostic_exit_at_least_0_4s_earlier": bool(a and b and a["frame"] - b["frame"] >= 8),
        "diagnostic_fewer_than_29_arrows": new["arrows_on_floor_14"] is not None
        and new["arrows_on_floor_14"] < 29,
        "diagnostic_floor_15_25_nutrients_24_or_more_battery": bool(
            b and b["battery"] >= 24 and b["nutrients"] == 25
        ),
        "diagnostic_peak_at_least_390": new["pictured_peak"]["score"] >= 390,
        "positive_control_late_pickup_then_ascent": pickup_then_ascent(controls[1])
        if pickup_then_ascent(controls[0])
        else None,
        "fresh_peak_maintained": output["fresh"]["score_change"] >= 0,
    }
    return {"criteria": criterion, "pairs": output}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("records", "installed", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.installed.resolve()), str(args.kit.resolve())]
    save(args.output, outcomes(args.records))
