"""Check selection from the eight fresh Linux games and the original package evidence."""

import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from results import HERE, comparisons, load, score


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def turns(folder):
    with tarfile.open(folder / "game.tar.gz") as archive:
        return [json.loads(s) for s in archive.extractfile("turns.jsonl")]


def verify():
    choice=load(HERE/"selection.json")
    result=comparisons()
    assert result==load(HERE/"results.json")
    pins=load(HERE/"frozen.json")
    assert choice["previous"]==pins["release"]
    if not result["qualified"]:
        assert choice["promoted"] is False and choice["selected"]==pins["release"]
        return
    sys.path.insert(0,str(HERE.parents[1]/"crate-pushing/goal-check"))
    from roster import read_circuit, compare_circuits
    stock=compare_circuits(read_circuit(HERE.parent/"visible-help/stock",pins["release"]),
                          read_circuit(HERE/"stock",pins["trial"]))
    assert stock==load(HERE/"stock.json")
    if not all(item["qualifies"] for item in stock.values()):
        assert not choice["promoted"] and choice["selected"]==pins["release"]
        return
    folder=HERE/"packaged-repeat"
    host = load(folder/"host.json")
    archive = load(folder/"artifact.json")
    assert host["workflow"] == archive["run"] == "50943974420" and host["attempt"] == "1"
    assert host["arch"] == "x86_64" and host["commit"] == "1caf1f6f1316995fb26d347b6d085511f2154f78"
    assert load(folder/"launch.json")["notebook"] == pins["trial"]
    repeated=score(folder)
    assert repeated==load(folder/"score.json")
    baseline=HERE/"linux/f/trial"
    original=load(baseline/"score.json")
    pairs=list(zip(turns(folder),turns(baseline),strict=True))
    actions=sum(all(a[k]==b[k] for k in ("frame","tool","params")) for a,b in pairs)
    pictures=sum(a["image_sha256"]==b["image_sha256"] for a,b in pairs)
    report=load(HERE/"installed-repeat.json")
    assert (actions,pictures)==(report["controls_matched"],report["pictures_matched"])
    assert original["seed"]==repeated["seed"]==report["seed"]
    valid=(repeated["win_tick"] is not None and repeated["win_tick"]==original["win_tick"]
           and repeated["clean"] and repeated["unproved"]==0 and repeated["confirmed"]
           and actions==pictures==299)
    assert choice["promoted"]==valid
    if valid:
        assert choice["selected"]==pins["trial"] and choice["stock_sha256"]==digest(HERE/"stock.json")
        assert choice["repeat_sha256"]==digest(HERE/"installed-repeat.json")
        assert choice["source_sha256"]==digest(HERE/"practice-source.tar.gz")
        assert choice["full_suite_sha256"]==digest(HERE/"installed-suite.txt")
        for name in ("packaged-suite.txt","installed-suite.txt"):
            suite=(HERE/name).read_text()
            assert "Ran 520 tests" in suite and suite.endswith("OK\n")
        with TemporaryDirectory() as d:
            with tarfile.open(HERE/"practice-source.tar.gz") as archive:
                archive.extractall(d,filter="data")
            subprocess.run([sys.executable,"build_submission.py","rebuilt.ipynb"],cwd=d,check=True)
            assert digest(Path(d)/"rebuilt.ipynb")==pins["trial"]


if __name__=="__main__":
    verify()
    print("Verified the notebook selection from the original game and package records.")
