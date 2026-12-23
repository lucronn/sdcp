"""Build the frozen camera-triggered practice intervention and play one native race."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from race import build_case, game, read, role_report, run

ROAD = "descent2"
SEED = 563074
CASES = ("control", "first-leading", "first-trailing", "second-leading", "second-trailing")
KEYS = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])


def choices():
    chosen = {}
    for life, rows in read(HERE / "approaches.json").items():
        for target in ("leading", "trailing"):
            choice = next(row for row in rows if row["target"] == target and row["route"]
                          and all(t["clear"] for t in row["committed_path"]))
            path = choice["route"]["moves"]
            keys = [KEYS[m] for m in path] + [[]] * (-len(path) % 4)
            name = life.split("-")[0] + "-" + target
            chosen[name] = dict(frame=choice["frame"], image=choice["image"], first=choice["ordinary"],
                                target=choice["box"], contact_frame=choice["frame"]+4+len(path),
                                programs=[keys[i:i+4] for i in range(0,len(keys),4)])
    return chosen


def intervention(case):
    if case == "control":
        return ""
    pick = choices()[case]
    return f"""
# A bounded registered camera experiment. This copy is for practice only.
from hashlib import sha256 as _refill_picture
_contest_step = Agent.step

def _refill_step(self, obs, tools):
    ordinary = _contest_step(self, obs, tools)
    start = {pick["frame"]}
    programs = {pick["programs"]!r}
    if obs.frame == start and _refill_picture(obs.image).hexdigest() == {pick["image"]!r}:
        assert [ordinary.tool, ordinary.params] == {pick["first"]!r}
        self._refill_next = start
    if getattr(self, '_refill_next', None) != obs.frame:
        return ordinary
    index = (obs.frame - start) // 4
    self._refill_next = obs.frame + 4 if index + 1 < len(programs) else None
    from gga.protocol import Action
    keys = programs[index]
    return Action('sequence', {{'steps': race_key_steps(keys)}}) if any(keys) else Action('skip', {{}})

Agent.step = _refill_step
"""


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case", choices=CASES)
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument("--play", action="store_true")
    modes.add_argument("--audit", action="store_true")
    args = cli.parse_args()
    root = args.root.resolve()
    if args.play:
        game(root, ROAD, "player", minutes=2, seed=SEED)
    elif args.audit:
        role_report(root, ROAD, "player", audit=True, study=root, courses={ROAD:(SEED,120,"player")})
    else:
        run(root, args.case, study=HERE, release=read(HERE/"release.json"),
            intervention=intervention, runner=__file__)
