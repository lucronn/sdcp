"""Rebuild the frozen notebook, then retain both players' first games on native Ubuntu."""
import json
from pathlib import Path
from runpy import run_path
import sys
from camera import archive
from flight_pair import BENCH, HERE, play, read


def run(root, case):
    root.mkdir(parents=True)
    evidence = root / "evidence"
    evidence.mkdir()
    selected, trial = root / "selected", root / "trial"
    stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(selected, notebook_release=read(HERE / "release.json"), keep_source_archive=True)
    kit = selected / "kit"
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](selected)
    (selected / "installed").symlink_to(selected / "source", target_is_directory=True)
    path=BENCH / "racing-health/racing-side-clearance"
    sys.path.insert(0,str(path))
    builder=run_path(str(path / "release_package.py"))["package"]
    record=builder(selected / "practice-source.tar.gz",kit,trial,study=HERE,test_pattern="test_shield_approach.py")
    if record != read(HERE / "package.json"):
        raise ValueError("Frozen notebook, sources or installed tests differ.")
    (evidence / "package.json").write_text(json.dumps(record,indent=2)+"\n")
    live = root / "live"
    for role in (("trial", "selected") if case == "g" else ("selected", "trial")):
        play(live,case,role,selected if role == "selected" else trial,kit)
    print(archive(live,case,evidence / f"ubuntu-{case}.tar.gz"),flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),sys.argv[2])
