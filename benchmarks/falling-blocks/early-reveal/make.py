"""Install the same reveal change on either frozen controller."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PREVIOUS = HERE.parent / "entry-frame"
RELEASE = BENCH / "maze-reserves/harvest-step"


def build(archive, kit, output, *, paired):
    package = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(archive) as files:
            files.extract("falling_blocks.py", root, filter="data")
        subprocess.run(["git", "apply", HERE / "reveal.patch"], cwd=root, check=True)
        return package(
            archive, kit, output, base=PREVIOUS if paired else RELEASE,
            updates={root / "falling_blocks.py": "falling_blocks.py",
                     HERE / "test_early_reveal.py": "tests/test_early_reveal.py"},
        )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("archive", "kit", "output"):
        parser.add_argument(name, type=lambda v: Path(v).resolve())
    parser.add_argument("--paired", action="store_true")
    print(build(**vars(parser.parse_args())))
