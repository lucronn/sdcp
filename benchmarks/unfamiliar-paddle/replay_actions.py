"""Replay the full stored strip and previous response through the served participant."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from check_external import contents


def replay(runtime, kit, archive):
    files = contents(archive)
    served = json.loads(files["served.json"])
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == served["agent"]
    sys.path[:0] = [str(runtime), str(kit)]
    from agent import Agent, component_boxes, game_thumbnail
    from gga.protocol import Observation, tools
    from PIL import Image

    participant = Agent()
    history = json.loads(files["pictures.json"])
    replies = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    info = history[0]["info"]
    seconds = json.loads(files["practice.json"])["game_s"]
    catalog = tools(info["width"], info["height"])
    mirror = None
    if served["paddle"]:
        from paddle import PaddlePlayer, paddle_controls

        assert (
            sha256((runtime / "paddle.py").read_bytes()).hexdigest() == served["paddle"]
        )
        side, keys = paddle_controls(info["controls"], info["description"])
        opposite = {"bottom": "top", "right": "left"}[side]
        mirror = PaddlePlayer((opposite, keys))
        transform = (
            Image.Transpose.FLIP_TOP_BOTTOM
            if side == "bottom"
            else Image.Transpose.FLIP_LEFT_RIGHT
        )

        def mirrored_picture(jpeg, width):
            return game_thumbnail(jpeg, width).transpose(transform)

    original_count = mirror_count = 0
    for packet, action in zip(history, replies, strict=True):
        frames = [(t, files["pictures/" + key + ".jpg"]) for t, key in packet["recent"]]
        obs = Observation(
            image=frames[-1][1],
            elapsed_s=packet["seconds"],
            info=dict(info, remaining_s=round(seconds - packet["seconds"], 5)),
            frames=frames,
            held=packet["held"],
            last_action=action["previous"],
            frame=packet["frame"],
        )
        reply = participant.step(obs, catalog)
        expected = action["tool"], action["params"]
        assert (reply.tool, reply.params) == expected, (
            packet["frame"],
            reply,
            expected,
        )
        original_count += 1
        if mirror:
            result = mirror.decide(obs, mirrored_picture, component_boxes)
            assert result == expected, (opposite, packet["frame"], result, expected)
            mirror_count += 1
    return dict(
        notebook=served["notebook"],
        original_actions=original_count,
        reflected_side=opposite if mirror else None,
        reflected_decisions_matching=mirror_count,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("runtime", "kit", "archive"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    print(
        json.dumps(
            replay(a.runtime.resolve(), a.kit.resolve(), a.archive.resolve()), indent=2
        )
    )
