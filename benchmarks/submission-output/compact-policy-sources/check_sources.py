"""Compare all real Python outputs and time the source cells in alternating order."""
from argparse import ArgumentParser
from contextlib import chdir, redirect_stdout, redirect_stderr
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from IPython.core.interactiveshell import InteractiveShell
from notebook_imports import python_cells

FIVE = {"corridor", "moving-lanes", "flap-flight", "minefield", "paddle"}


def compare(parent, trial, source, repeats=5):
    books = [json.loads(p.read_bytes()) for p in (parent,trial)]
    old,new = ({c["id"]:c for c in book["cells"]} for book in books)
    assert list(old)==list(new) and {k for k in old if old[k]!=new[k]}==FIVE
    expected = dict(python_cells(books[0]))
    assert expected and expected==dict(python_cells(books[1]))
    assert all((source/name).read_bytes()==value for name,value in expected.items())
    shell = InteractiveShell.instance()
    durations = {"parent":[],"compact":[]}
    for rep in range(repeats):
        for i in ((0,1) if rep%2==0 else (1,0)):
            with TemporaryDirectory() as tmp, chdir(tmp), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                modules = ["".join(cell["source"]) for cell in books[i]["cells"]
                           if "".join(cell["source"]).startswith("%%writefile ") or cell["id"] in FIVE]
                assert len(modules)==len(expected)
                timing = []
                for pass_number in range(2):
                    start=perf_counter()
                    for text in modules:
                        shell.run_cell(text,store_history=False).raise_error()
                    timing.append(round((perf_counter()-start)*1000,3))
                    actual={p.name:p.read_bytes() for p in Path(tmp).glob("*.py")}
                    if actual!=expected:
                        raise ValueError("The executing notebook did not restore every original module byte for byte")
                durations[("parent","compact")[i]].append(timing)
    files={n:{"bytes":len(v),"sha256":sha256(v).hexdigest()} for n,v in sorted(expected.items())}
    return {"parent":sha256(parent.read_bytes()).hexdigest(),"candidate":sha256(trial.read_bytes()).hexdigest(),
            "changed_cell_ids":sorted(FIVE),"source_files":files,"source_file_count":len(files),
            "python_bytes":sum(len(v) for v in expected.values()),"pairs":repeats,"cell_setup_ms":durations,
            "median_ms":{k:{"empty_directory":median(x[0] for x in v),"overwrite":median(x[1] for x in v)}
                         for k,v in durations.items()}}


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("parent","trial","source"):cli.add_argument(name,type=Path)
    args=cli.parse_args()
    print(json.dumps(compare(args.parent,args.trial,args.source),indent=2))
