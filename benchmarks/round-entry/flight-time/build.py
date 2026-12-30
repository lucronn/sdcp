"""Build the flight time notebook from the immutable revision 45 release."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "16800793c2210e11daf19b7857d4f5cd78bc26c71d680c99537fce223f3c1367"
MANIFEST = "5523e2764d121d5610f4149a17c5aa1eeb51e03dd2868da230d5e2bc413a1bfe"
BUILDER = "1351d9d5df45696f10729f8d8596db3124840534fc8c9d039352aeed0a3d2ebc"


def build(parent, source, kit, benchmarks, output, patch=HERE / "flight-time.patch", *, family="release-aim"):
    script = benchmarks / "round-entry/tap-response/build.py"
    assert sha256(script.read_bytes()).hexdigest() == BUILDER
    assert family == "release-aim" and patch.name == "flight-time.patch"
    shared = run_path(str(script))
    shared["PARENTS"][family] = (PARENT, MANIFEST)
    shared["build"](parent, source, kit, benchmarks, output, patch, family=family)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--patch", type=lambda path: Path(path).resolve(), default=HERE / "flight-time.patch")
    cli.add_argument("--base", dest="family", choices=("release-aim",), default="release-aim")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(cli.parse_args()))
