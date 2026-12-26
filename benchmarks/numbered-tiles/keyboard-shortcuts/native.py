"""Install both published sources, play the pinned upstream game, and export original cameras."""
from io import BytesIO
from pathlib import Path
from runpy import run_path
import shutil
import tarfile
import sys

from experiment import HERE, read, run

def stage_players(root, study=HERE, test_pattern="test_keyboard_finish.py"):
    selected, trial = root/"selected", root/"trial"
    bench=HERE.parents[1]
    prep=run_path(str(bench/"submission-output/public-roster/hosted-linux/prepare.py"))
    prep["stage"](selected,notebook_release=read(study/"release.json"),keep_source_archive=True)
    run_path(str(bench/"four-in-a-row/build.py"))["install_helpers"](selected)
    (selected/"installed").symlink_to(selected/"source",target_is_directory=True)
    kit=selected/"kit"
    folder=bench/"racing-health/racing-side-clearance"
    sys.path.insert(0,str(folder))
    package=run_path(str(folder/"release_package.py"))["package"]
    record=package(selected/"practice-source.tar.gz",kit,trial,study=study,test_pattern=test_pattern)
    if record!=read(study/"package.json"):
        raise ValueError("The published trial package did not reproduce")
    evidence=root/"evidence"
    evidence.mkdir()
    shutil.copy2(trial/"package.json",evidence/"package.json")
    return selected, trial, kit, evidence


def stage_upstream(root):
    prep=run_path(str(HERE.parents[1]/"submission-output/public-roster/hosted-linux/prepare.py"))
    pins=read(HERE.parent/"arrow-direction/archives.json")
    name="fifteen-upstream.tar.gz"
    raw=prep["fetch"]("https://github.com/lucronn/sdcp/releases/download/numbered-tile-arrow-direction/"+name)
    prep["verified"](raw,pins[name]["sha256"],name)
    with tarfile.open(fileobj=BytesIO(raw)) as archive:
        archive.extractall(root/"upstream",filter="data")
    return root/"upstream"


def main(root, case):
    selected, trial, kit, evidence = stage_players(root)
    result=run(root/"games",case,stage_upstream(root),kit,selected,trial,evidence)
    if not result["both_finished_cleanly"]:
        raise SystemExit("See the original games and result.json")

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    root.mkdir(parents=True)
    main(root,sys.argv[2])
