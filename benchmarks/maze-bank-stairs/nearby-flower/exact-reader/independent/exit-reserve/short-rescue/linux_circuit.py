"""Run and retain the short rescue's first ordinary Linux starter circuit."""
import json
from pathlib import Path
from runpy import run_path
import sys

from build import build


def run(project, study, parent, runner, collector, packer):
    expected = json.loads((Path(__file__).parent/"identity.json").read_bytes())
    harness = project/"runs/maze-bank-stairs-20261220/nearby-flower/exact-reader/built/candidate-project"
    dest = study/"linux"
    dest.mkdir(exist_ok=False)
    book = dest/"candidate.ipynb"
    assert build(parent,book) == expected
    run_path(str(runner))["run_job"](harness,project/"official",dest,"linux","ordinary","candidate",
                                    {"candidate":book},expected_notebook=expected["candidate"])
    run_path(str(collector))["collect"](dest,dest/"records",packer,["ordinary"])


if __name__=="__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
