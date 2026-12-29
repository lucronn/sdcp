"""Reproduce the positions, delivery and visible outcomes used in the two development replays."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evidence import Recordings
import panel
from panel import digest, read
from regrade import Judge


def jump(agent, player, obs):
    from flap_flight import field_bounds
    tracker = player.unfamiliar.timing.lift
    frame, x, y, _ = tracker.body
    assert frame == obs.frame
    view = agent.game_thumbnail(obs.image, 224)
    left, top, _, _ = field_bounds(view)
    return dict(frame=frame, jpeg=sha256(obs.image).hexdigest(), thumbnail=list(view.size),
                field_xy=[float(x), float(y)], thumbnail_xy=[float(left + x), float(top + y)],
                accepted_tap_samples=len(tracker.taps))


def lane(agent, frame, jpeg):
    from thrust_flight import field_bounds
    view = agent.game_thumbnail(jpeg, 320)
    bounds = field_bounds(view)
    left, top, _, _ = bounds
    runner, _, objects = agent.shooting_lane(jpeg)
    scale = 640 / view.width
    # Identify the falling square for the viewer. Another one enters at the top of frame 185.
    field = np.asarray(view.crop(bounds))
    pixels = np.ptp(field, axis=2) > 80
    boxes = agent.component_boxes(Image.fromarray(pixels.astype("uint8") * 255))
    centers = [((l + r) / 2, (t + b) / 2) for l, t, r, b in boxes
               if ((l + r) / 2, r - l) in objects and b - t >= .015 * field.shape[0]]
    assert sorted(x for x, _ in centers) == sorted(x for x, _ in objects)
    x, y = max(centers, key=lambda pair: pair[1])
    return dict(frame=frame, jpeg=sha256(jpeg).hexdigest(), runner_x=(runner + left) * scale,
                targets_x=sorted((x + left) * scale for x, _ in objects),
                lower_square_xy=[(left + x) * scale, (top + y) * scale],
                gap_px=sorted((x - runner) * scale for x, _ in objects))


def action(turn, obs):
    return dict(frame=obs.frame, tool=turn["tool"], params=turn["params"], held=obs.held["keys"],
                receipt=obs.last_action["tool"], accepted=obs.last_action["ok"])


def follow(judge, folder, name, card):
    import agent
    from gga.protocol import Observation, ToolSpec

    assert digest(Path(agent.__file__)) == card["agent"]
    player = agent.Agent()
    moves, readings = [], []
    frames = (24, 28, 32, 36) if name == "tappump" else (180, 184, 188, 200)
    matched = 0
    for turn, _, packet, tools, _ in judge.camera(folder, card["steps"], judge.serialize):
        obs = Observation(**packet)
        reply = player.step(obs, [ToolSpec(**tool) for tool in tools])
        assert (reply.tool, reply.params) == (turn["tool"], turn["params"]) and not reply.meta.get("error")
        matched += 1
        if obs.frame not in frames:
            continue
        moves.append(action(turn, obs))
        if name == "tappump":
            readings.append(jump(agent, player, obs))
        elif obs.frame == 184:
            assert agent.shot_alignment(obs)
            readings.append(lane(agent, 181, obs.frames[0][1]))
            readings.append(lane(agent, 184, obs.image))
        elif obs.frame == 188:
            readings.extend(lane(agent, round(seconds * 20), jpeg) for seconds, jpeg in obs.frames)
    assert matched == card["steps"] and tuple(m["frame"] for m in moves) == frames
    receipt = moves[1] if name == "tappump" else moves[2]
    assert receipt["accepted"] and receipt["receipt"] == "press_key" and receipt["held"] == ["Space"]
    if name == "tappump":
        start, arrival, after, _ = (r["field_xy"][1] for r in readings)
        assert readings[1]["accepted_tap_samples"] == 0 and readings[2]["accepted_tap_samples"] == 1
        result = dict(interval_ms=200, unit="thumbnail pixels",
                      fall_before=arrival - start, fall_after=after - arrival)
    else:
        # Use only the two readings available at the decision. Compare to the next observed gaps.
        first, last, delivered = readings[0], readings[1], readings[-1]
        earlier, = first["gap_px"]
        current, = last["gap_px"]
        estimate = current + (current - earlier) * 4 / 3
        for a, b in zip(readings, readings[1:]):
            x, y = a["lower_square_xy"]
            u, v = b["lower_square_xy"]
            assert 0 < x - u <= 8 * (b["frame"] - a["frame"]) and y < v
        result = dict(unit="pixels at 640 by 400", estimated_gap=round(estimate, 3),
                      observed_gaps=delivered["gap_px"], nearest_gap=min(delivered["gap_px"], key=abs))
        result["lower_square_gap"] = delivered["lower_square_xy"][0] - delivered["runner_x"]
    return dict(matched=matched, moves=moves, readings=readings, measurement=result,
                records=card["scores"]["30"]["records"])


def extract(args):
    judge = Judge(args.benchmarks, args.kit, args.cache)
    sys.path[:0] = [str(args.modules), str(args.source)]
    recordings = Recordings(args.benchmarks)
    report = {}
    with TemporaryDirectory() as tmp:
        for name in ("tappump", "upshot"):
            path = args.calibration / name
            game = read(path / "result.json")
            archive = path / "pictures.tar.xz"
            assert game["game"] == name and digest(archive) == game["archive"]
            recordings.restore(archive, game["players"], Path(tmp) / name)
            folder = Path(tmp) / name / "r28"
            card = game["players"]["r28"]
            assert all(digest(folder / key) == pin for key, pin in card["evidence"].items())
            report[name] = follow(judge, folder, name, card)
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    panel.arguments(parser)
    for key in ("modules", "calibration"):
        parser.add_argument(key, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(extract(parser.parse_args()), allow_nan=False, indent=2))
