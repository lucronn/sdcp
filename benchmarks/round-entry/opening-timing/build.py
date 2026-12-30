"""Build the steering comparison notebook from the immutable revision 50 release."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
MANIFEST = "55e37d4fd4efc9cfd51cffade67355ef4ee52061d3fab39cca76ffc2251a7827"
BUILDER = "1351d9d5df45696f10729f8d8596db3124840534fc8c9d039352aeed0a3d2ebc"


def build(parent, source, kit, benchmarks, output, patch=HERE / "opening-timing.patch", *, family="monochrome"):
    script = benchmarks / "round-entry/tap-response/build.py"
    assert sha256(script.read_bytes()).hexdigest() == BUILDER
    assert family == "monochrome" and patch.name == "opening-timing.patch"
    shared = run_path(str(script))
    shared["PARENTS"][family] = (PARENT, MANIFEST)
    shared["build"](parent, source, kit, benchmarks, output, patch, family=family)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--patch", type=lambda path: Path(path).resolve(), default=HERE / "opening-timing.patch")
    cli.add_argument("--base", dest="family", choices=("monochrome",), default="monochrome")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(cli.parse_args()))
