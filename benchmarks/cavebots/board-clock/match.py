"""Alternate the installed players on archived JPEGs with one active decision at a time."""
from argparse import ArgumentParser
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
import platform
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

from prepare_players import BENCH, HERE, HOSTED, PARENT, check_install, digest, read

ROLES = ("selected", "trial")
CAMERAS = read(HERE / "cameras.json")
PAIRS = 8


@contextmanager
def restore(case, local):
    if local:
        yield local[case]
        return
    scouting = HERE.parent / "scouting-order"
    if case == "july-trial":
        tag = "serial-cave-mining"
        scouting /= "confirmation"
    elif case.startswith("full-"):
        tag = "mine-scouting-full-games"
    else:
        tag = "mine-scouting-evidence"
    archive = read(scouting / "archives.json")[case]
    tools = run_path(str(BENCH / "maze-control-clock/verify.py"))
    with TemporaryDirectory() as temp:
        root = Path(temp)
        file = tools["fetch"](root, tag, archive["name"], archive["sha256"])
        assert file.stat().st_size == archive["bytes"]
        tools["unpack"](file, root / case)
        yield root / case


@contextmanager
def participant(args):
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as worker:
        try:
            if worker.stdout.readline().strip() != "ready":
                raise RuntimeError(f"Failed to preload camera for {args[4]}")
            yield worker
        finally:
            worker.stdin.close()
            if worker.wait():
                raise RuntimeError(f"Participant {args[4]} failed with exit {worker.returncode}")


def time_pairs(players, output):
    with ExitStack() as stack, output.open("x") as out:
        workers = {role: stack.enter_context(participant(args)) for role, args in players.items()}
        for pair in range(PAIRS):
            for role in ROLES if pair % 2 == 0 else ROLES[::-1]:
                worker = workers[role]
                print("time", file=worker.stdin, flush=True)
                ns = json.loads(worker.stdout.readline())
                assert len(ns) == 449 and all(type(n) is int and n > 0 for n in ns)
                print(json.dumps(dict(pair=pair + 1, role=role, ns=ns)), file=out, flush=True)
            print(output.parent.name, pair + 1, flush=True)


def run(root, kit, selected, trial, local):
    assert len(read(HOSTED / "inputs.json")["files"]) == 102
    for name, expected in read(HOSTED / "inputs.json")["files"].items():
        assert digest(kit / name) == expected
    check_install(selected.parent, selected, read(PARENT / "package.json"))
    check_install(trial.parent, trial, read(HERE / "package.json"))
    evidence = root / "evidence"
    evidence.mkdir(exist_ok=True)
    identity = dict(system=platform.system(), machine=platform.machine(), python=platform.python_version(),
                    selected=read(PARENT / "package.json")["notebook"], trial=read(HERE / "package.json")["notebook"])
    with (evidence / "host.json").open("x") as out:
        json.dump(identity, out, indent=2)
    for name, hashes in CAMERAS.items():
        with restore(name, local) as camera:
            assert all(digest(camera / f) == expected for f, expected in hashes.items()), name
            dest = evidence / name
            dest.mkdir(exist_ok=True)
            players = {}
            for role, source in zip(ROLES, (selected, trial), strict=True):
                args = [sys.executable, "-B", HERE / "reader.py"]
                inputs = [role, source, kit, camera]
                subprocess.run([*args, "trace", *inputs, dest / f"{role}.json"], check=True)
                players[role] = [*args, "time", *inputs]
            assert read(dest / "selected.json")["evidence"] == read(dest / "trial.json")["evidence"], name
            if not name.startswith("full-"):
                time_pairs(players, dest / "clocks.jsonl")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--local", type=Path, nargs=3, metavar=("KIT", "SELECTED", "TRIAL"))
    cli.add_argument("--cameras", type=Path, nargs=len(CAMERAS))
    opts = cli.parse_args()
    if not __debug__:
        cli.error("Enable assertions for the replay comparison.")
    root = opts.root.resolve()
    paths = opts.local or [root / "selected/kit", root / "selected/source", root / "trial/installed"]
    local = {p.name: p.resolve() for p in opts.cameras or ()}
    if local and local.keys() != CAMERAS.keys():
        cli.error("Supply every original camera in cameras.json")
    run(root, *(path.resolve() for path in paths), local)
