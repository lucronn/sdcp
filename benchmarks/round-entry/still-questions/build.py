"""Build the still-question notebook from the immutable revision 39 release."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "df927dd4b9903894655a0832031a6395e58adb7f7adb9a08dd045e8f33c1522b"
MANIFEST = "63ea2c31b838698c1f57efacf1efcbc9a85fc177c2a014bf52af147b8c9a78bc"
BUILDER = "1351d9d5df45696f10729f8d8596db3124840534fc8c9d039352aeed0a3d2ebc"


def build(parent, source, kit, benchmarks, output, patch=HERE / "still-questions.patch", *, family="first-round"):
    script = benchmarks / "round-entry/tap-response/build.py"
    assert sha256(script.read_bytes()).hexdigest() == BUILDER
    assert family == "first-round" and patch.name == "still-questions.patch"
    shared = run_path(str(script))
    shared["PARENTS"][family] = (PARENT, MANIFEST)
    shared["build"](parent, source, kit, benchmarks, output, patch, family=family)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--patch", type=lambda path: Path(path).resolve(), default=HERE / "still-questions.patch")
    cli.add_argument("--base", dest="family", choices=("first-round",), default="first-round")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(cli.parse_args()))
