"""Render the registered film without shadowing the field drawing function."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for argument in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(argument, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new output file")
    script = Path(__file__).with_name("film.py")
    pins = json.loads((args.lab / "registration.json").read_bytes())["tools"]
    assert sha256(script.read_bytes()).hexdigest() == pins["film.py"]
    render = run_path(str(script))["render"]
    print(json.dumps(render(args.lab.resolve(), args.benchmarks.resolve(), args.fonts.resolve(),
                            args.output.resolve()), indent=2))
