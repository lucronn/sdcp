"""Play the eight registered independent JPEG courses with one verified contestant."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE = Path(__file__).resolve().parent


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("role", choices=("installed", "candidate"))
    for name in ("source", "sdk", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    spec = spec_from_file_location("registered_courses", HERE.parent / "next-refill/courses.py")
    courses = module_from_spec(spec)
    spec.loader.exec_module(courses)
    courses.play(args, directory=HERE, seed_start=43153, seed_step=613)
