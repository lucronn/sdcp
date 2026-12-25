"""Install the public quoted-menu player and the frozen crop repair on Linux."""
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from freeze_build import HERE, BENCH, build_crop, read


def run(root):
    out=root/"evidence"
    out.mkdir(parents=True)
    old,new=root/"previous",root/"candidate"
    stage=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(old,notebook_release=read(HERE.parent/"release.json"),keep_source_archive=True)
    run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](old)
    kit=old/"kit"
    build_crop(old/"practice-source.tar.gz",kit,new)
    for name in ("practice-source.tar.gz","sdcp-contest.ipynb","package.json","installed-tests.txt"):
        shutil.copyfile(new/name,out/name)
    for script,args in ((HERE.parent/"score_panel.py", ["compare",old,new,out,"--clipped"]),
                        (HERE/"trace.py", [new/"installed",out/"crop-trace.json"]),
                        (HERE.parent/"play_quoted.py", [root/"games",kit,old,new,out,"--clipped"])):
        subprocess.run([sys.executable,script,*args],check=True)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
