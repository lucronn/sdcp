"""Reconcile every trial turn, its first changed arrow and the resulting pickup and crossing."""
import argparse
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
QUAL = BENCH / "maze-flower-approach/shared-arrow/pictured-landings/qualification"
sys.path.insert(0, str(QUAL))
from measure import compare_day
sys.path.insert(0, str(BENCH / "maze-reserves/visible-charge"))
from outcomes import clean_receipt, frames, ledger, read, save


def pursuits(root, seconds):
    package = root / "packages/trial"
    sys.path[:0] = [str(package / "installed"), str(package / "kit")]
    import agent
    settings = read(package / "kit/games.json")["games"]["blarglike"]
    info = {k: settings[k] for k in ("controls", "description")}
    info.update(width=1600, height=1000, fps=20, grid_frames=4)
    game = root / "games/trial"
    player = agent.Agent()
    events = []
    previous = agent.MazeReserves.pickup_approach

    def record(reserve, cells, position, stairs, charge, proposed, fallback, nutrients):
        first = reserve.pursuit_left is None
        chosen = previous(reserve, cells, position, stairs, charge, proposed, fallback, nutrients)
        if reserve.taking_pickup_step:
            events.append(dict(frame=row["frame"], first=first, position=position, stairs=stairs, charge=charge,
                               target=reserve.target, proposed=proposed, fallback=fallback, chosen=chosen,
                               nutrients=nutrients, jpeg=row["image_sha256"]))
        return chosen

    with patch.object(agent.MazeReserves, "pickup_approach", record):
        for row, jpeg in frames(game / "decisions.zst", ledger(game)):
            info["remaining_s"] = seconds - row["seconds"]
            obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], image=jpeg, info=info,
                                  last_action=row["previous"], held={"keys": [], "buttons": []})
            result = player.step(obs, [])
            if (result.tool, result.params) != (row["tool"], row["params"]):
                raise ValueError(f"Different trial action at frame {row['frame']}")
            if events and events[-1]["frame"] == row["frame"]:
                events[-1]["issued"] = (result.tool, result.params) == ("press_key", {"key": events[-1]["chosen"]})
    return events


def picture(row):
    return dict(frame=row["frame"], seconds=row["seconds"], jpeg=row["image_sha256"], hud=row["hud"],
                position=(row.get("maze_tiles") or "").find("@"))


def after_fork(rows, first):
    index = next(i for i, turn in enumerate(rows) if turn["frame"] == first["frame"])
    origin = rows[index]
    floor, food = (origin["hud"][k] for k in ("floor", "nutrients"))
    start = picture(origin)
    steps = dict(start=start, receipt=rows[index+1]["previous"], landing=None, pickup=None, next_floor=None)
    for row in rows[index+1:]:
        hud = row.get("hud")
        if not hud:
            continue
        if hud["floor"] == floor + 1:
            steps["next_floor"] = picture(row)
            break
        if hud["floor"] != floor or hud["battery"] <= 0 or hud["nutrients"] < food:
            break
        position = (row.get("maze_tiles") or "").find("@")
        if steps["landing"] is None and position >= 0 and position != start["position"]:
            steps["landing"] = picture(row)
        if steps["pickup"] is None and hud["nutrients"] > food:
            steps["pickup"] = picture(row)
    return steps


def score(root, case, study):
    config = read(study)
    seconds = config["seconds"]
    pins = {r: study.parent / name for r, name in config["pins"].items()}
    result = compare_day(case, root / "records", days=config["days"], pins=pins, seconds=seconds)
    events = pursuits(root, seconds)
    fork = result["first_different_action"]
    pair = {}
    for role in ("parent", "trial"):
        rows = ledger(root / "games" / role)
        player = result["players"][role]
        player["furthest_floor"] = max(r["hud"]["floor"] for r in rows if r.get("hud"))
        player["clean_receipts"] = sum(clean_receipt(b,a) for a,b in zip(rows,rows[1:]))
        native, = read(root / "games" / role / "gga_run_details.json")["per_game_results"]
        if player["clean_receipts"] != len(rows)-1 or native["picture_stats"]["drawn"] != seconds * 20:
            result["eligible"] = False
        if fork:
            pair[role] = after_fork(rows, fork)
    mark = next((m for m in events if fork and m["frame"] == fork["frame"]), None)
    confirmed = bool(mark and mark["first"] and mark["issued"] and mark["target"] > mark["charge"] - 1
                     and fork["same_picture"] and fork["selected"] == ["press_key", {"key": mark["fallback"]}]
                     and fork["trial"] == ["press_key", {"key": mark["chosen"]}])
    gain = None
    if confirmed:
        old, new = (pair[r]["next_floor"] for r in ("parent", "trial"))
        if old and new:
            gain = {k: new["hud"][k] - old["hud"][k] for k in ("battery", "nutrients")}
    result.update(pursuits=events, first_outcomes=pair, confirmed=confirmed, crossing_gain=gain)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case")
    cli.add_argument("--study", type=Path, default=HERE / "study.json")
    a = cli.parse_args()
    result = score(a.root.resolve(), a.case, a.study.resolve())
    save(a.root / "evidence/score.json", result)
    print(result["eligible"], result["confirmed"], result["trial_minus_selected"], result["crossing_gain"])
