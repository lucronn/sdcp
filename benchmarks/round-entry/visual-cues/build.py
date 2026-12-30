"""Build the visual response notebook from the immutable revision 41 release."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "5832329e62791ba174fd8cda276aa993cfbe95a12a02aeaffc1d26d364760810"
MANIFEST = "eee1d19892611c4f47700b971bc7aa9a4e523b2fe2dbddcefb8a1f9eb3dde075"
BUILDER = "1351d9d5df45696f10729f8d8596db3124840534fc8c9d039352aeed0a3d2ebc"


def build(parent, source, kit, benchmarks, output, patch=HERE / "visual-cues.patch", *, family="late-skip"):
    script = benchmarks / "round-entry/tap-response/build.py"
    assert sha256(script.read_bytes()).hexdigest() == BUILDER
    assert family == "late-skip" and patch.name == "visual-cues.patch"
    shared = run_path(str(script))
    shared["PARENTS"][family] = (PARENT, MANIFEST)
    shared["build"](parent, source, kit, benchmarks, output, patch, family=family)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--patch", type=lambda path: Path(path).resolve(), default=HERE / "visual-cues.patch")
    cli.add_argument("--base", dest="family", choices=("late-skip",), default="late-skip")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(cli.parse_args()))
