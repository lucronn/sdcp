"""Replay the selected game to the first intercept or the trial to the end."""
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "early-refill"))
import replay


def watch(agent, events):
    original = agent.LastFlower.choose

    def observe(chase, cells, hud, proposed, obs):
        choice = original(chase, cells, hud, proposed, obs)
        if choice:
            pos = cells.index("@")
            dest = pos + agent.CrossingRoutes.OFFSETS[agent.DUNGEON_KEYS.index(choice)]
            assert cells[dest] == "." and chase.expected[0][0] == dest
            events.append(dict(frame=obs.frame, seconds=obs.elapsed_s, jpeg=sha256(obs.image).hexdigest(),
                               position=pos, flower=cells.index("f"), charge=hud["battery"],
                               proposed=proposed, chosen=choice, remaining=list(chase.expected)))
        return choice

    return patch.object(agent.LastFlower, "choose", observe)


if __name__ == "__main__":
    replay.main(__doc__, study=HERE, monitor=watch, prefix=912)
