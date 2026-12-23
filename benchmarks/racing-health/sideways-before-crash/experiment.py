"""Play one frozen two-minute experiment on the public Off Line road."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from choices import CASES, HERE, ROAD, SEED

sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from race import build_case, game, read, role_report, run

PARENT = HERE.parent / "narrow-edge-width"


def intervention(case):
    if case == "control":
        return ""
    choice = read(HERE / "choices.json")[case]
    return f"""
# One frozen timing experiment in the organizer's practice game.
from hashlib import sha256 as _timing_picture
_parent_timing_step = Agent.step

def _timing_step(self, obs, tools):
    reply = _parent_timing_step(self, obs, tools)
    if obs.frame == {choice["frame"]} and _timing_picture(obs.image).hexdigest() == {choice["image"]!r}:
        from gga.protocol import Action
        assert [reply.tool, reply.params] == {choice["initial"]!r}
        return Action(*{choice["replacement"]!r})
    return reply

Agent.step = _timing_step
"""


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=CASES)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--play", action="store_true")
    modes.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.play:
        game(root, ROAD, "player", minutes=2, seed=SEED)
    elif args.audit:
        role_report(root, ROAD, "player", audit=True, study=root, courses={ROAD: (SEED, 120, "player")})
    else:
        run(
            root,
            args.case,
            study=HERE,
            release=read(PARENT / "release.json"),
            intervention=intervention,
            runner=__file__,
        )
