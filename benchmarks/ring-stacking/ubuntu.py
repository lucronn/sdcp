"""Rebuild the original contestants and replay the three independent board sizes on Ubuntu."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from build import BASE, BENCH, build
from play import play

HERE = Path(__file__).resolve().parent


def main(root):
    selected = json.loads((BASE/"package.json").read_bytes())
    base = root/"selected"
    prep = BENCH/"submission-output/public-roster/hosted-linux/prepare.py"
    run_path(str(prep))["stage"](base, notebook_release={**selected,"release":"nearby-cave-dig"},
                                keep_source_archive=True)
    kit, source = base/"kit",base/"source"
    parent_archive = next(p for p in base.glob("*.gz") if sha256(p.read_bytes()).hexdigest()==selected["source"])
    build_info=build(parent_archive,kit,root/"build")
    expected=json.loads((HERE/"package.json").read_bytes())
    assert build_info==expected
    target=root/"evidence"
    target.mkdir()
    (target/"build.json").write_text(json.dumps(build_info,indent=2)+"\n")
    books={"release":base/"sdcp-contest.ipynb","trial":root/"build/sdcp-contest.ipynb"}
    for case in ("wide","narrow","four"):
        play(source,kit,books["release"],books["trial"],root/"games",[case])
        for role in books:
            name=role+"-"+case
            folder=root/"games"/name
            card=root/"games"/(name+".json")
            shutil.copyfile(card,target/card.name)
            note=json.loads(card.read_bytes())
            subprocess.run([sys.executable,"-B",BENCH/"animated-number-merge/pack_game.py",
                            folder,target/name,target/(name+".tar.gz"),note["notebook"]],check=True)
    print("Three recorded pairs",flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
