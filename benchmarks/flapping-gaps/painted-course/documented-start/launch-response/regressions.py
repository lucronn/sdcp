"""Replay all earlier flight and mixed-game organizer requests against the frozen notebook."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent


def checks(earlier, mixed, sdk, selected, trial, output, *, study=HERE):
    output.mkdir()
    package = study/"package.json"
    flight = run_path(str(HERE.parents[1]/"earlier_cameras.py"))["check"](
        earlier,trial,sdk,output/"flight",candidate_manifest=package)
    eight = run_path(str(HERE.parent/"mixed_camera.py"))["compare"](
        mixed,sdk,selected,trial,output/"mixed",trial_package=package,trial_name="revised")
    return {"flight":flight,"mixed":eight}


if __name__ == "__main__":
    print(json.dumps(checks(*map(Path,sys.argv[1:])),indent=2))
