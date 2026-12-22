"""Measure ordinary decision CPU on each notebook's own first live maze recording."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"moving-lanes/transfer/color-reads"))
from measure import sample


def own_run(source, kit, game):
    actual = json.loads((game/"practice.json").read_bytes())["notebook_sha256"]
    row = sample(source.resolve(), kit.resolve(), game.resolve())
    assert row["controls"]["matching"] == row["controls"]["turns"] and row["controls"]["first_difference"] is None
    row["notebook"] = actual
    return row


def paired(kit, old_source, new_source, old_game, new_game):
    current = json.loads((HERE/"remembered-build.json").read_bytes())
    groups = [(old_source,old_game,current["parent"]), (new_source,new_game,current["notebook"])]
    samples = [[],[]]
    for source, game, pin in groups:
        assert json.loads((game/"practice.json").read_bytes())["notebook_sha256"] == pin
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            book=Path(tmp)/"notebook.ipynb"
            subprocess.run([sys.executable,"build_submission.py",book],cwd=source,check=True)
            assert sha256(book.read_bytes()).hexdigest()==pin
    for pair in range(5):
        for i in ((0,1) if pair%2==0 else (1,0)):
            src,game,_ = groups[i]
            result = subprocess.check_output([sys.executable,__file__,kit,src,game,"--sample"])
            samples[i].append(json.loads(result))
    return {"clock":"thread_time_ns inside Agent.step","platform":platform.platform(),
            "runs":{title:{"median_cpu_ms":median(r["cpu_ms"] for r in rows),
                           "median_p95_ms":median(r["p95_ms"] for r in rows),"samples":rows}
                    for title,rows in zip(("earlier","revised"),samples,strict=True)}}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("kit",type=Path)
    cli.add_argument("paths",nargs="+",type=Path)
    cli.add_argument("--sample",action="store_true")
    a=cli.parse_args()
    if a.sample:
        source,game=a.paths
        print(json.dumps(own_run(source,a.kit,game)))
    else:
        print(json.dumps(paired(a.kit,*a.paths),indent=2))
