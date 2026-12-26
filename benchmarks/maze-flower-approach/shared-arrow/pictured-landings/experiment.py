"""Play one registered two-minute maze game or audit it from its original camera."""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATES = {"oct17": "2033-10-17", "oct18": "2033-10-18"}
SECONDS = 120


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("play", "audit"))
    parser.add_argument("day", choices=DATES)
    parser.add_argument("role", choices=("parent", "trial"))
    for name in ("package", "kit", "runs"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument("--records", type=Path, default=HERE / "records")
    args = parser.parse_args()
    sys.path.insert(0, str(HERE.parent / "ten-minutes"))
    pin_file = "release.json" if args.role == "parent" else "package.json"
    pins = json.loads((HERE / pin_file).read_bytes())
    day = DATES[args.day]
    case = args.day + "-" + args.role
    folder = args.runs / case
    if args.operation == "play":
        from play import play

        play(
            args.role,
            args.package,
            args.kit,
            folder,
            pins=pins,
            board_date=date.fromisoformat(day),
            seconds=SECONDS,
        )
    else:
        from audit import audit

        audit(
            args.role,
            args.package / "installed",
            args.kit,
            folder,
            args.records / case,
            expected_seconds=SECONDS,
            day=day,
            pins=pins,
        )


if __name__ == "__main__":
    main()
