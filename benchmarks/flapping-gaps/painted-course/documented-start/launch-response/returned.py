"""Verify the private Kaggle download and run it on all four public starter openings."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from trials import BENCH, HERE, STUDY, load


def returned(root, sdk, previous_archive, *, study=HERE, previous_study=None):
    host = root/"private-kaggle/hosted"
    pkg = load(study/"package.json")
    report = load(host/"hosted.json")
    if (report["status"],report["is_private"],report["enable_internet"],report["release_notebook"]) != (
            "COMPLETE",True,False,pkg["notebook"]):
        raise ValueError("Different Kaggle save or incomplete execution")
    book = root/"candidate/sdcp-contest.ipynb"
    pulled = host/"returned.ipynb"
    verify = run_path(str(BENCH/"submission-output/kaggle-save/recheck_circuit.py"))["verify_notebooks"]
    verify(book,pulled,pkg,report)
    helpers = {f.name:dict(bytes=f.stat().st_size,sha256=sha256(f.read_bytes()).hexdigest())
               for f in (host/"helpers").glob("*.so")}
    selected = STUDY.parent/"court-and-opening/flap-window/native-print/shared-reader"
    if helpers != load(selected/"kaggle/helpers.json") or sorted(helpers) != pkg["native_helpers"]:
        raise ValueError("Unexpected Kaggle-built helpers")
    public = study/"kaggle"
    public.mkdir(exist_ok=True)
    shutil.copyfile(host/"hosted.json",public/"hosted.json")
    shutil.copyfile(host/"submission.parquet",public/"save-output.parquet")
    (public/"helpers.json").write_text(json.dumps(helpers,indent=2,sort_keys=True)+"\n")
    package = root/"returned-package"
    package.mkdir()
    (package/"sdcp-contest.ipynb").symlink_to(pulled)
    (package/"installed").symlink_to(root/"candidate/installed",target_is_directory=True)
    subprocess.run([sys.executable,BENCH/"unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py",
        root/"stock","--kit",sdk,"--candidate",package,"--expected-notebook",report["returned_sha256"]],check=True)
    archive = root/"returned-starters.tar.gz"
    run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"](root/"stock/records",archive)
    result = run_path(str(STUDY.parent/"court-and-opening/starters.py"))["check"](
        previous_archive,archive,studies=(previous_study or selected,study))
    (public/"starters.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__ == "__main__":
    print(json.dumps(returned(*map(Path,sys.argv[1:])),indent=2))
