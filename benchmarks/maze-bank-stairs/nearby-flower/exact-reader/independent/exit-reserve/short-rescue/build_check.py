"""Verify the frozen contestant using this host's normal builder and test suite."""
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

from build import build

HERE = Path(__file__).resolve().parent
ACTIVE = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"


def verify(host, project, official, parent, output, variant=HERE):
    expected = json.loads((variant/"identity.json").read_bytes())
    builder = build if variant == HERE else run_path(str(variant/"build.py"))["build"]
    study = project/"runs/maze-bank-stairs-20261220/nearby-flower/exact-reader"
    registry = project/"runs/verified-notebooks/current.ipynb"
    assert sha256(registry.read_bytes()).hexdigest() == ACTIVE
    suite = study/"built/candidate-project" if host=="linux" else project
    log_file = output/f"{host}-suite.txt"
    with TemporaryDirectory(prefix="short-rescue-suite-") as tmp, log_file.open("x") as log:
        scratch = Path(tmp)
        book = scratch/"candidate.ipynb"
        result = builder(parent,book)
        assert result == expected
        sources = json.loads((study/"built/identity.json").read_bytes())["candidate_sources"]
        sources["agent.py"] = expected["agent_sha256"]
        (scratch/"identity.json").write_text(json.dumps(dict(candidate_sources=sources)))
        def command(*args):
            subprocess.run([sys.executable,*args],check=True,stdout=log,stderr=subprocess.STDOUT)
        command(study/"tools/extract_runtime.py",book,scratch/"trial",expected["candidate"])
        command(study/"tools/suite.py",suite,official,scratch)
        command(scratch/"candidate-project/build_submission.py",scratch/"ordinary.ipynb")
        assert (scratch/"ordinary.ipynb").read_bytes() == book.read_bytes()
        native = sorted(f.name for f in (scratch/"trial").glob("*.so"))
        log.flush()
        summary = log_file.read_text()
        counts = re.findall(r"^Ran (\d+) tests? in ",summary,re.MULTILINE)
        assert len(native)==6 and len(counts)==1 and re.search(r"^OK$",summary,re.MULTILINE)
        assert sha256(registry.read_bytes()).hexdigest() == ACTIVE
        report = dict(host=host,**expected,active=ACTIVE,builder_matches=True,native=native,
                      suite_source=str(suite.relative_to(project)),tests=int(counts[0]))
    (output/f"{host}-checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__=="__main__":
    verify(sys.argv[1],*(Path(x).resolve() for x in sys.argv[2:]))
