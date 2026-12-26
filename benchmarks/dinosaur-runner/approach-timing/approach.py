"""Replay the released notebook up to its last two chances to jump."""
import argparse
import json
from pathlib import Path
import sys

from score import Recording


def inspect(archive, installed, kit, collision):
    sys.path[:0] = [str(installed), str(kit)]
    import agent
    from gga import protocol
    from kaggle_evaluation.gga.gga_inference_server import _reconstruct_observation

    game = Recording(archive)
    assert game.verify(("original", "release"))["replies"] == 599
    contestant = agent.Agent()
    tools = protocol.tools(800, 600)
    rows = []
    for picture, turn in zip(game.stream, game.turns, strict=True):
        frame = turn["frame"]
        def jpeg(key):
            return game.files["pictures/" + key + ".jpg"]
        strip = [(t, jpeg(key)) for t, key in picture["recent"]]
        obs = _reconstruct_observation(dict(image=jpeg(picture["image"]), frame=frame, elapsed_s=turn["seconds"],
            frames=strip, held=picture["held"], last_action=turn["previous"],
            info={**game.stream[0]["info"], "remaining_s":game.practice["game_s"]-turn["seconds"]}))
        action = contestant.step(obs, tools)
        assert [action.tool, action.params] == game.controls[frame]
        if frame in (collision-8, collision-4):
            runner = contestant.unfamiliar.runner
            width, height = runner.actor_size
            pictures = [agent.game_thumbnail(image,384) for _,image in strip[-3:]]
            heads = [agent.runner_head(image,runner.anchor,width,height,runner.floor) for image in pictures]
            rows.append(dict(frame=frame, camera=game.images[frame], control=game.controls[frame],
                        head_rows=heads, standing_head_row=runner.floor-height,
                        forecasts_landing=agent.returning_to_ground(pictures[-1],obs,runner.anchor,width,height,runner.floor),
                        recovery_seconds=runner.jump_recovery))
        if frame == collision:
            break
    if len(rows) != 2:
        raise ValueError("The camera lacks the two input opportunities before impact")
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("archive","installed","kit"):
        p.add_argument(key, type=lambda v: Path(v).resolve())
    p.add_argument("--collision", type=int, required=True)
    a=p.parse_args()
    print(json.dumps(inspect(a.archive,a.installed,a.kit,a.collision), indent=2))
