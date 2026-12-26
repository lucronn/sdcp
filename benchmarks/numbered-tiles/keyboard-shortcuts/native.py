"""Install both published sources, play the pinned upstream game, and export original cameras."""
from io import BytesIO
from pathlib import Path
from runpy import run_path
import shutil
import tarfile
import sys

from experiment import HERE, read, run

def main(root, case):
    selected, trial = root/"selected", root/"trial"
    bench=HERE.parents[1]
    prep=run_path(str(bench/"submission-output/public-roster/hosted-linux/prepare.py"))
    prep["stage"](selected,notebook_release=read(HERE/"release.json"),keep_source_archive=True)
    run_path(str(bench/"four-in-a-row/build.py"))["install_helpers"](selected)
    (selected/"installed").symlink_to(selected/"source",target_is_directory=True)
    kit=selected/"kit"
    folder=bench/"racing-health/racing-side-clearance"
    sys.path.insert(0,str(folder))
    package=run_path(str(folder/"release_package.py"))["package"]
    record=package(selected/"practice-source.tar.gz",kit,trial,study=HERE,test_pattern="test_keyboard_finish.py")
    if record!=read(HERE/"package.json"):
        raise ValueError("The published trial package did not reproduce")
    evidence=root/"evidence"
    evidence.mkdir()
    shutil.copy2(trial/"package.json",evidence/"package.json")
    pins=read(HERE.parent/"arrow-direction/archives.json")
    name="fifteen-upstream.tar.gz"
    raw=prep["fetch"]("https://github.com/lucronn/sdcp/releases/download/numbered-tile-arrow-direction/"+name)
    prep["verified"](raw,pins[name]["sha256"],name)
    with tarfile.open(fileobj=BytesIO(raw)) as archive:
        archive.extractall(root/"upstream",filter="data")
    result=run(root/"games",case,root/"upstream",kit,selected,trial,evidence)
    if not result["both_finished_cleanly"]:
        raise SystemExit("See the original games and result.json")

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    root.mkdir(parents=True)
    main(root,sys.argv[2])
