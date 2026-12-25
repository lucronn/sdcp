"""Rebuild the frozen practice notebook and run its installed tests."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(archive, kit, output, *, other_button=False, per_word=False):
    parent = json.loads((BENCH / "four-color-memory/four-sampled-colors/recurring-readings/release.json").read_bytes())
    rival = HERE / "other-button"
    study = rival / "per-word" if per_word else (rival if other_button else HERE)
    trial = json.loads((study / "candidate.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest() != parent["source"]:
        raise ValueError("Unexpected starting notebook source")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(archive) as packed:
        packed.extractall(staged, filter="data")
    steps = [(HERE, "test_word_shapes.py")]
    if other_button or per_word:
        steps.append((rival, "test_other_button.py"))
    if per_word:
        steps.append((study, "test_per_word.py"))
    for directory, test in steps:
        subprocess.run(["patch", "-p1", "-i", directory / "reader.patch"], cwd=staged, check=True)
        shutil.copyfile(directory / test, staged / "tests" / test)
    if sha256((staged / "button_print.py").read_bytes()).hexdigest() != trial["reader"]:
        raise ValueError("Reader differs from the frozen source")
    return pack_staged(staged, kit, output, parent, trial)


if __name__ == "__main__":
    from argparse import ArgumentParser
    cli = ArgumentParser(description=__doc__)
    for field in ("archive","kit","output"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--other-button",action="store_true")
    cli.add_argument("--per-word",action="store_true")
    args = cli.parse_args()
    print(build(args.archive.resolve(),args.kit.resolve(),args.output.resolve(),
                other_button=args.other_button,per_word=args.per_word))
