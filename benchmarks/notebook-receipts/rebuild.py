"""Restore the selected player from bar-redraw and the published, digest-checked builders."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys


def rebuild(source, kit, benchmarks, output):
    def run(script, *args):
        subprocess.run([sys.executable, "-B", script, *args], check=True)

    output.mkdir(parents=True)
    previous = output / "coverage"
    run(benchmarks / "unfamiliar-game-coverage/build.py", source, previous, "combined")
    for name, builder, options in (
        ("drags", "directed-drags/build_drag.py", []),
        ("slides", "settled-slides/build_slide.py", []),
        ("motion", "merge-motion/build_motion.py", []),
        ("legal", "merge-motion/build_motion.py", ["--legal"]),
        ("timing", "merge-timing/build_timing.py", []),
        ("opening", "pointer-openings/build_opening.py", []),
        ("alignment", "merge-alignment/build_alignment.py", []),
        ("exclusions", "target-exclusions/build_exclusions.py", []),
        ("trail", "trail-escape/build_escape.py", []),
    ):
        run(benchmarks / builder, previous / "sdcp-contest.ipynb", source, output / name, *options)
        previous = output / name
    run(Path(__file__).with_name("build_receipts.py"), previous / "sdcp-contest.ipynb",
        source, kit, benchmarks, output / "receipts")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    rebuild(args.source.resolve(), args.kit.resolve(), args.benchmarks.resolve(), args.output.resolve())
