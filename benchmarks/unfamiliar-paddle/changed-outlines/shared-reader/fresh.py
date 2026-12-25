"""Play the released and patched notebooks through the same native Mac practice gateway."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from games import play, audit


def fresh(work, original_kit, source, before, after):
    work.mkdir()
    kit = work / "kit"
    run_path(str(HERE.parents[1] / "prepare.py"))["prepare"](original_kit, kit, None)
    parent = HERE.parents[2] / "four-color-memory/visible-click-response/contest-selection/release.json"
    pins = {"parent": json.loads(parent.read_bytes()), "trial": json.loads((HERE / "candidate.json").read_bytes())}
    records = work / "games"
    play(records, kit, source, before, after, pins=pins, day="2029-03-09", seed_salt="shared-outline-rows")
    report = audit(records, pins=pins)
    (work / "fresh.json").write_text(json.dumps(report, indent=2) + "\n")
    archive = run_path(str(HERE.parents[2] / "mixed-practice-roster/evidence.py"))["archive"]
    archive(records, work / "mac-courts.tar.gz")
    return report


if __name__ == "__main__":
    fresh(*(Path(s).resolve() for s in sys.argv[1:]))
