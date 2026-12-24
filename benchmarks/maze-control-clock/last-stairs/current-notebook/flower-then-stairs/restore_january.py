"""Rebuild the downloaded players and read every camera file in the dedicated January repeat."""
from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit_pair import audit
from linux import build, read

sys.path.insert(0, str(HERE.parents[3] / "flight-closing"))
from verify import fetch


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    receipt = read(HERE / "january-archive.json")
    archive = fetch(cache, "maze-current-deadline", receipt["asset"], receipt["sha256"])
    if archive.stat().st_size != receipt["bytes"]:
        raise ValueError("The downloaded camera archive has a different size")
    with TemporaryDirectory(dir=cache) as temporary:
        stages = Path(temporary)
        build(stages, study=HERE)
        games = stages / "games"
        games.mkdir()
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", games], check=True)
        actual = audit(stages, games, "january", builds=HERE / "builds.json", schedule_file=HERE / "january-schedule.json")
        if actual != read(HERE / "mac-january.json"):
            raise ValueError("Full extraction did not reproduce the streamed Mac scorecard")
    players = actual["comparison"]
    return {"sha256": receipt["sha256"], "full_extraction_matches": True,
            "valid_comparison": actual["valid_comparison"],
            "confirmed": {k: players[k]["best"]["score"] for k in ("release", "trial")},
            "missing_frames": {k: players[k]["first_missing_frames"] for k in ("release", "trial")}}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.cache.resolve())
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
