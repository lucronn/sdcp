"""Run a camera-registered single-reply practice change through the public organizer."""

from argparse import ArgumentParser
from pathlib import Path

from race import game, read, role_report, run


def registered_intervention(study, case):
    if case == "control":
        return ""
    choice = read(study / "choices.json")[case]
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


def registered_main(
    study, road, seed, cases, parent, runner, *, intervention=None, course=None
):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=cases)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--play", action="store_true")
    modes.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if course is not None:
        road, seed = course(args.case)
    if args.play:
        game(root, road, "player", minutes=2, seed=seed)
    elif args.audit:
        role_report(
            root,
            road,
            "player",
            audit=True,
            study=root,
            courses={road: (seed, 120, "player")},
        )
    else:
        run(
            root,
            args.case,
            study=study,
            release=read(parent / "release.json"),
            intervention=intervention
            or (lambda case: registered_intervention(study, case)),
            runner=runner,
        )
