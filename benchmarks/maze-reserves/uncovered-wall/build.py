from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    cli = ArgumentParser(description="Build the frozen maze opening trial from the selected source archive.")
    for name in ("archive", "kit", "root"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    build = run_path(str(HERE.parent / "short-crossing/build.py"))["build"]
    print(build(args.archive.resolve(), args.kit.resolve(), args.root.resolve(), study=HERE,
                patch_name="opening.patch", test_name="test_uncovered_opening.py"))
