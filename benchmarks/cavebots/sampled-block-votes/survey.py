"""Record which current samples the packaged participant had to classify again."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def positions(flags):
    return [i for i, flag in enumerate(flags) if flag]


def observe(install, kit, game):
    sys.path[:0] = [str(install), str(kit), str(HERE.parents[1] / "unfamiliar-paddle")]
    import agent
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client

    record = json.loads((game / "practice.json").read_bytes())
    package = json.loads((HERE / "package.json").read_bytes())
    assert record["notebook_sha256"] == package["notebook"]
    serialize = Client("127.0.0.1").serialize_request
    player = agent.Agent()
    vote, tiles = agent.cave_sample_vote, agent.cave_tiles
    vote.cache_clear()
    events = []
    misses = []

    def counted(sample):
        before = vote.cache_info().misses
        result = vote(sample)
        misses.append(vote.cache_info().misses != before)
        return result

    def inspected(view):
        misses.clear()
        blocks = tiles(view)
        assert len(misses) == len(agent.CAVE_BLOCK_CENTERS)
        events.append({"frame": turn["frame"], "jpeg": turn["image_sha256"],
                       "calculated": positions(misses), "occupied": positions(
                           pt in blocks for pt in agent.CAVE_BLOCK_CENTERS)})
        return blocks

    agent.cave_sample_vote = counted
    agent.cave_tiles = inspected
    try:
        for turn, _, packet, tools, _ in camera_turns(game, record["steps"], serialize):
            action = player.step(SimpleNamespace(**packet), tools)
            assert (action.tool, action.params) == (turn["tool"], turn["params"])
    finally:
        agent.cave_sample_vote = vote
        agent.cave_tiles = tiles
    return {"notebook": package["notebook"], "turns": record["steps"],
            "blocks_per_survey": len(agent.CAVE_BLOCK_CENTERS), "surveys": events}


if __name__ == "__main__":
    print(json.dumps(observe(*map(Path, sys.argv[1:])), separators=(",", ":")))
