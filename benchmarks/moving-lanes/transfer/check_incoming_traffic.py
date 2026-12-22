"""Evaluate inferred incoming traffic against later pictures kept out of the participant."""

from argparse import ArgumentParser
import json
from pathlib import Path

import moving_lanes as m


def evaluate(root):
    ps = json.loads((root / "pictures.json").read_bytes())

    def rgb(key):
        return m.half_image((root / "pictures" / (key + ".jpg")).read_bytes())

    first = ps[0]
    court = m.PaintedCourt.calibrate(rgb(first["recent"][0][1]), rgb(first["image"]))
    boards = [court.read(rgb(p["image"])) for p in ps]
    early = [court.read(rgb(p["recent"][0][1])) for p in ps]
    history = m.TrafficHistory()
    totals = {}
    repeats = {}
    routes = []
    for i, (packet, board, old) in enumerate(zip(ps, boards, early, strict=True)):
        history.record(packet["seconds"], board)
        if board is None or old is None:
            continue
        lanes = m.lanes_before_move(
            old, board, packet["seconds"] - packet["recent"][0][0], m.painted_shift
        )
        history.extend(board, lanes, 0.2, 3.2)
        for row in range(board.divider + 1, len(lanes) - 1):
            lane = lanes[row]
            if not any(a < 0 or b > board.width for a, b in lane.spans):
                continue
            if str(row) not in repeats:
                repeats[str(row)] = {
                    "first_seconds": packet["seconds"],
                    "apparent_period": round(history.repeated(row, 0.2), 3),
                }
            for steps in (4, 8, 12):
                if i + steps >= len(ps) or boards[i + steps] is None:
                    continue
                dt = ps[i + steps]["seconds"] - packet["seconds"]
                later = boards[i + steps]
                total = totals.setdefault(
                    str(round(dt, 1)), dict(safe_forecasts=0, vehicle_overlap=0)
                )
                for x in range(10, board.width - 10, 5):
                    back = x - dt * lane.speed
                    if 0 <= back < board.width:
                        continue
                    if not later.visible[row, x - 5 : x + 6].all():
                        continue
                    if lane.clearance(x, dt, dt) < board.pitch * 0.45:
                        continue
                    total["safe_forecasts"] += 1
                    if later.strips[row, x - 5 : x + 6].any():
                        total["vehicle_overlap"] += 1
        if len(routes) < 10:
            action = m.road_to_pavement(board, lanes, 0.2, 0.275, 0.05, partial=False)
            if action not in (None, (0, 0)):
                routes.append([packet["seconds"], list(action)])
    return dict(
        camera=root.name,
        frame_pairs=len(ps),
        repeat_seen=repeats,
        comparisons=totals,
        first_full_road_plans=routes,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    print(json.dumps(evaluate(parser.parse_args().recording), indent=2))
