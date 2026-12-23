"""Exercise both organizer save layouts in a clean hosted Linux worker."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
RUNNER = HERE.parents[1] / "submission-output/public-roster/rehearse-20261219.py"


def save_layouts(sources, output, expected_notebook=None, expected_helpers=None):
    base=Path("/kaggle")
    entry=Path("/entry.ipynb")
    identity=sha256(entry.read_bytes()).hexdigest()
    if expected_notebook is None:
        expected_notebook=json.loads((HERE/"selection.json").read_bytes())["selected"]
    assert identity==expected_notebook
    output.mkdir(parents=True)
    inputs=base/"input"
    inputs.mkdir()
    results={}
    for case,relative in (("nested","competitions/generalist-gaming-agent"),("flat","generalist-gaming-agent")):
        mount=inputs/relative
        work=base/"working"
        work.mkdir()
        mount.mkdir(parents=True)
        for package in ("gga","kaggle_evaluation"):
            shutil.copytree(sources/"kit"/package,mount/package,ignore=shutil.ignore_patterns("__pycache__"))
        evidence=output/case
        evidence.mkdir()
        with (evidence/"process.log").open("w") as out:
            subprocess.run([sys.executable,RUNNER,"--cells"],cwd=work,check=True,stdout=out,stderr=subprocess.STDOUT,
                           env={k:v for k,v in os.environ.items() if k not in ("KAGGLE_IS_COMPETITION_RERUN","PYTHONPATH")})
        for name in ("entry.json","submission.parquet"):
            shutil.copyfile(work/name,evidence/name)
        record=json.loads((work/"entry.json").read_bytes())
        rows=pl.read_parquet(work/"submission.parquet").to_dicts()
        assert record["notebook_sha256"]==identity
        if expected_helpers is None:
            assert len(record["compiled_helpers"])==6
        else:
            assert sorted(record["compiled_helpers"])==sorted(expected_helpers)
        assert Path(record["sdk_path"]).is_relative_to(mount)
        assert rows==[{"game_id":"placeholder","score":0.0}]
        results[case]=dict(cells=record["cells"],notebook=identity,sdk=record["sdk_path"],rows=rows)
        if expected_helpers is not None:
            results[case]["compiled_helpers"]=record["compiled_helpers"]
        shutil.rmtree(work)
        shutil.rmtree(mount)
    (output/"saves.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("sources",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--notebook-sha256", help="Expected identity for a separately frozen notebook")
    p.add_argument("--expected-helpers", nargs="+", help="Exact shared-library names in the installed package")
    args=p.parse_args()
    save_layouts(args.sources.resolve(),args.output.resolve(),args.notebook_sha256,args.expected_helpers)
