"""Build two measured parent notebooks and cross the registered replies on their own cameras."""

import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / "visible-lookahead"))
from pair import capture, check_player, game, read, role_report, save, stage

SUITE = read(HERE / "suite.json")
ROLES = ("release", "trial")
PARENTS = {r: HEALTH / n for r, n in SUITE["parents"].items()}
IDS = {r: read(s / "builds.json")["trial"] for r, s in PARENTS.items()}
CASES = {
    case: (SUITE["roads"][case.split("-")[0]]["seed"], 120, ROLES[i % 2])
    for i, case in enumerate(SUITE["cases"])
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stage_parents(root):
    source = read(PARENTS["release"] / "release.json")
    assert source == read(PARENTS["trial"] / "release.json")
    stage(root, notebook_release=source)
    for role, study in PARENTS.items():
        dest = root / role
        shutil.copytree(root / "source", dest)
        subprocess.run(
            ["patch", "-p1", "-i", study / "planner.patch"], cwd=dest, check=True
        )
        subprocess.run(
            [sys.executable, "build_submission.py", root / (role + ".ipynb")],
            cwd=dest,
            check=True,
        )
        check_player(root, role, IDS[role])


def patch_text(case, role):
    road = case.split("-")[0]
    targets = read(HERE / "choices.json")[road]
    other = "trial" if role == "release" else "release"
    events = {
        f: (targets[str(f)][role]["picture"], targets[str(f)][other]["action"])
        for f in SUITE["cases"][case]
    }
    return f"""
# Diagnostic only. The parent processes the ordinary observation and updates its state every tick.
from hashlib import sha256 as _test_picture
_test_programs = {events!r}
_normal_step = Agent.step

def _test_step(self, obs, tools):
    action = _normal_step(self, obs, tools)
    target = _test_programs.get(obs.frame)
    if target is not None and _test_picture(obs.image).hexdigest() == target[0]:
        from gga.protocol import Action
        return Action(*target[1])
    return action

Agent.step = _test_step
"""


def prepare(root, case):
    ids = {}
    for role in ROLES:
        src = root / role / "agent.py"
        book = root / (role + ".ipynb")
        assert dict(agent=digest(src), notebook=digest(book)) == IDS[role]
        if SUITE["cases"][case]:
            with src.open("a") as f:
                f.write(patch_text(case, role))
            subprocess.run(
                [sys.executable, "build_submission.py", book],
                cwd=src.parent,
                check=True,
            )
        ids[role] = dict(agent=digest(src), notebook=digest(book))
        check_player(root, role, ids[role])
    save(root / "builds.json", ids)
    return ids


def pin(root, parents, case):
    root.mkdir()
    (root / "kit").symlink_to(parents / "kit", target_is_directory=True)
    for role in ROLES:
        shutil.copytree(
            parents / role,
            root / role,
            ignore=shutil.ignore_patterns("*.so", "__pycache__"),
        )
        shutil.copyfile(parents / (role + ".ipynb"), root / (role + ".ipynb"))
    return prepare(root, case)


def run(root, case):
    def builder(dest, _):
        stage_parents(dest)
        assert prepare(dest, case) == read(HERE / "builds.json")[case]

    capture(
        root,
        case,
        study=root,
        courses=CASES,
        runner=__file__,
        audit=True,
        builder=builder,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("case", choices=CASES)
    m = p.add_mutually_exclusive_group()
    m.add_argument("--audit", choices=ROLES)
    m.add_argument("--play", choices=ROLES)
    args = p.parse_args()
    root = args.root.resolve()
    if args.play:
        seed, seconds, _ = CASES[args.case]
        game(root, args.case, args.play, minutes=seconds / 60, seed=seed)
    elif args.audit:
        role_report(root, args.case, args.audit, audit=True, study=root, courses=CASES)
    else:
        run(root, args.case)
