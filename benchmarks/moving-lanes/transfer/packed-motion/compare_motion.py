"""Compare both motion readers on every eligible lane through the ordinary game entry point."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "multiple-frogs"))
from replay import replay

PINS = {"earlier": "72eac4105f32ad1e373b006dbab2b52117107f7f7a135a541f4350402c7dbcaa",
        "revised": "2f59d87f3c2f7ba0688d757a6125400d5cd4e30a5e0c2cf09af6b35d7433ab11"}
GAMES = ("combined-live-may", "onward-earlier-july", "onward-earlier-august")


def verify_sources(earlier, revised):
    with TemporaryDirectory() as tmp:
        for role, source in [("earlier", earlier), ("revised", revised)]:
            notebook = Path(tmp) / "test.ipynb"
            subprocess.run([sys.executable, "build_submission.py", notebook], cwd=source, check=True)
            assert sha256(notebook.read_bytes()).hexdigest() == PINS[role]


def compare(earlier, revised, kit, camera):
    sys.path[:0] = [str(earlier.resolve()), str(kit.resolve())]
    import moving_lanes
    spec = spec_from_file_location("packed_lane_motion", revised / "moving_lanes.py")
    optimized = module_from_spec(spec)
    sys.modules[spec.name] = optimized
    spec.loader.exec_module(optimized)
    original = moving_lanes.painted_shift
    shifts = Counter()

    def check(before, now, row):
        old = original(before, now, row)
        new = optimized.painted_shift(before, now, row)
        if old != new:
            raise ValueError(f"Row {row} diverged: {old} vs {new}")
        shifts[str(old)] += 1
        return old

    with patch.object(moving_lanes, "painted_shift", check):
        controls = replay(earlier, kit, camera)
    assert controls["turns"] == controls["matching"] and shifts
    return {"camera": camera.name, "camera_sha256": sha256((camera / "pictures.json").read_bytes()).hexdigest(),
            "shifts": dict(shifts), "matching_calls": sum(shifts.values()), "controls": controls}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("earlier", "revised", "kit", "originals"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify_sources(args.earlier, args.revised)
    print(json.dumps({g: compare(args.earlier, args.revised, args.kit, args.originals/g)
                      for g in GAMES}, indent=2))
