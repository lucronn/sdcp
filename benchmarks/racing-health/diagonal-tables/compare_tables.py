"""Check every lookup byte and time uncached builds in alternating order."""
from argparse import ArgumentParser
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys
from time import thread_time_ns

from play import BASE, HERE, digest, read


def load(folder, role, package):
    path = folder / "agent.py"
    pins = read(package / "package.json")
    if digest(path) != pins["agent"]:
        raise ValueError(f"Unexpected {role} agent")
    spec = importlib.util.spec_from_file_location(role, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[role] = module
    spec.loader.exec_module(module)
    return module.race_color_tables


def measure(selected, trial, variant):
    sys.path.insert(0, str(selected))
    functions = {"selected": load(selected, "selected", BASE), "trial": load(trial, "trial", variant)}
    timings = {role: [] for role in functions}
    expected = functions["selected"]()
    assert len(expected) == 196608
    for pair in range(50):
        for role in (reversed(functions) if pair % 2 else functions):
            build = functions[role]
            build.cache_clear()
            start = thread_time_ns()
            data = build()
            elapsed = thread_time_ns() - start
            if data != expected or build() is not data:
                raise AssertionError(f"Lookup or cache mismatch on pair {pair}")
            timings[role].append(elapsed)
    return dict(
        bytes=len(expected), digest=sha256(expected).hexdigest(), cpu_ns=timings,
        median_us={role: median(clock) / 1000 for role, clock in timings.items()},
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("selected", type=Path)
    cli.add_argument("trial", type=Path)
    cli.add_argument("--prepared", action="store_true")
    args = cli.parse_args()
    variant = HERE / "prepared" if args.prepared else HERE
    print(json.dumps(measure(args.selected.resolve(), args.trial.resolve(), variant), indent=2))
