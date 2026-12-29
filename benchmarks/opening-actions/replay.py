"""Restore the local or returned notebook and replay the four verified trial cameras."""
from argparse import ArgumentParser
from contextlib import chdir
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    cli.add_argument("--local", action="store_true")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use Python -I -B with assertions enabled")
    judge = run_path(str(Path(__file__).with_name("compare.py")))
    plan, score = judge["checked"](args.lab, args.benchmarks)
    prior = judge["driver"]["previous"](args.benchmarks, "replay.py")
    with TemporaryDirectory() as folder, chdir(folder):
        report = prior["replay"](args.lab, args.benchmarks, args.kit, plan, score, args.local)
    prior["driver"]["save"](args.output, report)
    print(report["source"], report["matching_actions"], "matched")
