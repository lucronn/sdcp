"""Install and check both published notebook paths on a fresh Ubuntu runner."""
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from build import BENCH, CLOCK, HERE, PARENT, build, read


def main(root):
    evidence=root/"evidence"
    evidence.mkdir(parents=True,exist_ok=True)
    prev,trial=root/"original",root/"candidate"
    stage=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(prev,notebook_release=read(PARENT/"release.json"))
    run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](prev)
    source=root/"clock-source.tar.gz"
    with urlopen("https://github.com/lucronn/sdcp/releases/download/mac-stock-clock-comparison/practice-source.tar.gz",timeout=90) as r:
        source.write_bytes(r.read())
    kit=prev/"kit"
    build(source,kit,trial)
    for name in ("practice-source.tar.gz","sdcp-contest.ipynb","package.json","installed-tests.txt"):
        shutil.copyfile(trial/name,evidence/name)
    subprocess.run([sys.executable,HERE/"score_panel.py","compare",prev,trial,evidence],check=True)
    subprocess.run([sys.executable,HERE/"play_quoted.py",root/"games",kit,prev,trial,evidence],check=True)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
