"""Compare the two actual downloads on the ordinary short practice circuit and both saves."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[4]
HOST=BENCH/"submission-output/public-roster/hosted-linux"
sys.path[:0]=[str(HOST),str(BENCH/"crate-pushing/goal-check")]
from prepare import stage
from roster import compare_circuits, read_circuit, retain_circuit


def compare_public(root, releases=None, *, save_layouts=True):
    root.mkdir(parents=True)
    if releases is None:
        original = {"release": "hidden-log-evidence",
                    "source": "5307b5782b000c4ff290fc6649d007c77cade7af82dc7e78306ba2c65adaa8ae",
                    "notebook": json.loads((HERE.parent / "notebooks.json").read_bytes())["previous"]}
        releases = (original, json.loads((HERE / "release.json").read_bytes()))
    records=[]
    for role, pins in zip(("previous", "candidate"), releases, strict=True):
        install=root/role
        stage(install,notebook_release=pins)
        book=install/"sdcp-contest.ipynb"
        target=root/"evidence"/role
        target.mkdir(parents=True)
        shutil.copyfile(install/"stage.json",target/"stage.json")
        if role == "candidate" and save_layouts:
            subprocess.run(["sudo","install","-d","-o",str(os.getuid()),"-g",str(os.getgid()),"/kaggle"],check=True)
            subprocess.run(["sudo","install","-m","0444",book,"/entry.ipynb"],check=True)
            subprocess.run([sys.executable,BENCH/"four-color-memory/sequences/save_layouts.py",install,target/"saves",
                            "--notebook-sha256",pins["notebook"]],check=True)
        circuit=install/"circuit"
        subprocess.run([sys.executable,install/"source/practice_notebook.py",book,circuit,
                        "--official",install/"kit","--games","all","--minutes",".5","--practice-date","2026-07-23",
                        "--hash-frames","--reuse-tool-catalog"],check=True)
        retain_circuit(circuit,target,pins["notebook"])
        raw=read_circuit(circuit,pins["notebook"],raw=True)
        retained=read_circuit(target,pins["notebook"])
        assert raw==retained
        records.append(retained)
    rows=compare_circuits(*records)
    (root/"evidence/comparison.json").write_text(json.dumps(rows,indent=2)+"\n")
    print({name:row["qualifies"] for name,row in rows.items()},flush=True)
    if not all(row["qualifies"] for row in rows.values()):
        raise SystemExit("At least one game missed its registered conditions")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--releases", nargs=2, type=Path, metavar=("PREVIOUS", "CANDIDATE"),
                        help="Two public release manifests, in playback order")
    parser.add_argument("--no-save-layouts", action="store_true",
                        help="Play the two stock circuits without setting up Linux /kaggle mounts")
    args = parser.parse_args()
    registered = [json.loads(path.read_bytes()) for path in args.releases] if args.releases else None
    compare_public(args.output.resolve(), registered, save_layouts=not args.no_save_layouts)
