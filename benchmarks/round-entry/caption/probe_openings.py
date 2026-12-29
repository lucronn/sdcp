"""Measure every combination of a prior launch picture and same-family instructions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def measure(modules, kit, root):
    sys.path[:0] = [str(modules), str(kit)]
    import agent
    from gga.protocol import Observation, tools

    probes = run_path(str(root / "contrast/probe_openings.py"),
                      init_globals=dict(Observation=Observation, agent=agent, tools=tools))
    build = json.loads((modules.parent / "build.json").read_bytes())
    for name, expected in build["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == expected
    rounds = (*run_path(str(root / "contrast/transfer.py"))["ROUNDS"], "contrast", "intent", "resolve")
    assert len(rounds) == 18
    report = {family: probes["matrix"](root, rounds, family) for family in ("runner", "drag")}
    return dict(notebook=build["notebook"], order=rounds, **report)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "root"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(**vars(args)), indent=2))
