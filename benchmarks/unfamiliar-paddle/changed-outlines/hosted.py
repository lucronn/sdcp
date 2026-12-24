"""Build Linux helpers for both releases and run the registered archive and live comparisons."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from games import HERE, audit, play, read
from measure import measure
from package import build

BENCH = HERE.parents[1]


def main(root):
    root.mkdir()
    stage = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    parent, trial = root/"parent", root/"trial"
    pins = read(HERE/"builds.json")
    stage(parent, notebook_release=pins["parent"], keep_source_archive=True)
    cell, = [c for c in read(parent/"sdcp-contest.ipynb")["cells"] if c["id"]=="native-helpers"]
    subprocess.run([sys.executable,"-c","".join(cell["source"])+"\nassert len(results)==6 and all(results.values())"],
                   cwd=parent/"source",check=True)
    build(parent/"practice-source.tar.gz",parent/"kit",trial)
    archives=HERE.parent/"pointer/acknowledged/mac"
    evidence=root/"evidence"
    evidence.mkdir()
    measure(parent/"source",trial/"installed",parent/"kit",archives,evidence/"recorded")
    with (evidence/"editors.json").open("w") as out:
        subprocess.run([sys.executable,HERE/"measure.py","editors",trial/"installed",parent/"kit",archives],
                       stdout=out,check=True)
    court=root/"kit"
    run_path(str(HERE.parent/"prepare.py"))["prepare"](parent/"kit",court,None)
    records=root/"games"
    play(records,court,trial/"installed",parent/"sdcp-contest.ipynb",trial/"sdcp-contest.ipynb")
    (evidence/"fresh.json").write_text(json.dumps(audit(records),indent=2)+"\n")
    archive=run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"]
    archive(records,evidence/"ubuntu-courts.tar.gz")


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
