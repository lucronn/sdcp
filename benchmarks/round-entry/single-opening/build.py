"""Build the single-opening notebook from the immutable revision 37 release."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "6f6929b9b267e0605abb3c23d69b7afcc0882cd98e33470c91c2c5c1d5c024f1"
MANIFEST = "59e79aeea506aac268e9599c04ae07d297b1d4cbb98d514687c68b09eac52705"
BUILDER = "1351d9d5df45696f10729f8d8596db3124840534fc8c9d039352aeed0a3d2ebc"


def build(parent, source, kit, benchmarks, output, patch=HERE / "single-opening.patch", *, family="round-roles"):
    script = benchmarks / "round-entry/tap-response/build.py"
    assert sha256(script.read_bytes()).hexdigest() == BUILDER
    assert family == "round-roles" and patch.name == "single-opening.patch"
    shared = run_path(str(script))
    shared["PARENTS"][family] = (PARENT, MANIFEST)
    shared["build"](parent, source, kit, benchmarks, output, patch, family=family)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--patch", type=lambda path: Path(path).resolve(), default=HERE / "single-opening.patch")
    cli.add_argument("--base", dest="family", choices=("round-roles",), default="round-roles")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(cli.parse_args()))
