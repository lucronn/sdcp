"""Compare every reply in the two complete practices with a cleanly restored player."""
from argparse import ArgumentParser
from contextlib import chdir
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def compare(args):
    reader = run_path(str(Path(__file__).with_name("openings.py")))
    with TemporaryDirectory() as work, chdir(work):
        runtime = reader["restore"](args, Path(work))
        games = {}
        for task, end in (("Walk", 896), ("Slide", 596)):
            packets, evidence = reader["camera"](args, task, end)
            actual = reader["actions"](packets, evidence["original_controls"])
            by_frame = {item["frame"]: item for item in actual}
            differences = []
            for obs, row, _ in packets:
                expected = dict(frame=obs.frame, tool=row["tool"], params=row["params"])
                replay = by_frame.get(obs.frame, dict(frame=obs.frame, tool="skip", params={}))
                if replay != expected:
                    differences.append(dict(recorded=expected, replay=replay))
            games[task] = dict(evidence=evidence["evidence"], replies=len(packets), actions=len(actual),
                               matching=len(packets) - len(differences), differences=differences)
        assert Path(sys.modules["agent"].__file__).resolve() == Path(work).resolve() / "agent.py"
    return dict(notebook=reader["digest"](args.notebook), runtime=runtime, games=games,
                passed=all(not game["differences"] for game in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "benchmarks", "notebook", "walk_run", "merge_run", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
        cli.error("Use -I -B and keep assertions enabled")
    report = compare(args)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print({k: v["matching"] for k, v in report["games"].items()})
    raise SystemExit(0 if report["passed"] else 1)
