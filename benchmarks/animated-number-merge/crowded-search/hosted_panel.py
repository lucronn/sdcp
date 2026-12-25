"""Install both public notebooks before replaying the registered continuation panels."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from panel import HERE, SELECTED

def run(root):
    bench = HERE.parents[1]
    stage = run_path(str(bench / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    helpers = run_path(str(bench / "four-in-a-row/build.py"))["install_helpers"]
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    for role, study in (("previous", SELECTED), ("trial", HERE)):
        package = root / role
        stage(package, notebook_release=json.loads((study/"release.json").read_bytes()))
        if role == "trial":
            import os
            helpers(package)
            tests = subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],
                                   cwd=package/"source", env={**os.environ,"PYTHONPATH":str(package/"kit")},
                                   stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            (evidence/"installed-tests.txt").write_text(tests.stdout)
            tests.check_returncode()
            assert "Ran 875 tests" in tests.stdout and tests.stdout.rstrip().endswith("OK")
        shutil.copyfile(package/"stage.json",evidence/(role+"-install.json"))
        subprocess.run([sys.executable, HERE/"panel.py", role, package, evidence],check=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    run(p.parse_args().root.resolve())
