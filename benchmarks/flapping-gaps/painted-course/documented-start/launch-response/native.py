"""Rebuild on Ubuntu from the recorded parent release and play the April 30 pair."""
from pathlib import Path
from runpy import run_path
import json
import platform
import sys
from trials import BENCH, CASES, HERE, STUDY, load, trials


def native(root):
    parent, trial = root/"parent",root/"candidate"
    prepare = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](parent,notebook_release={
        **load(HERE.parent/"package.json"),"release":"painted-flight-practice",
        "source_asset":"flight-shared-start-source.tar.gz","notebook_asset":"flight-shared-start.ipynb"
    },keep_source_archive=True)
    sdk = parent/"kit"
    (parent/"installed").symlink_to(parent/"source",target_is_directory=True)
    packaged = run_path(str(HERE/"build.py"))["build"](parent/"practice-source.tar.gz",sdk,trial)
    if packaged != load(HERE/"package.json"):
        raise ValueError("Ubuntu rebuilt a different notebook")
    run_path(str(STUDY/"stage.py"))["stage"](sdk,root/"kit-april30",920,680)
    trials(root,parent,trial,CASES[:1])
    out = root/"reader-evidence"
    out.mkdir()
    cameras = run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](
        root,out/"launch-ubuntu.tar.gz",["april30-parent","april30-revised"])
    (out/"environment.json").write_text(json.dumps({"platform":platform.platform(),"python":sys.version,
        "package":packaged,"archive":cameras},indent=2)+"\n")
    for role in ("parent","revised"):
        receipt = load(root/f"april30-{role}"/"practice.json")
        if receipt["steps"] != 149 or any(receipt[k] for k in ("dropped","refused","agent_errors")):
            raise ValueError(f"Incomplete Ubuntu camera on {role}")


if __name__ == "__main__":
    native(Path(sys.argv[1]).resolve())
