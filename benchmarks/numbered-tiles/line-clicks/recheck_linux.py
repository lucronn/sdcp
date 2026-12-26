"""Re-score a retained native Ubuntu run without replaying or replacing any of its games."""
from hashlib import file_digest
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from measure import HERE,measure,read,save

def recheck(original,work):
    previous=work/"previous"
    host=run_path(str(HERE.parents[1]/"submission-output/public-roster/hosted-linux/prepare.py"))
    host["stage"](previous,notebook_release=read(HERE/"release.json"))
    live=work/"live"
    origin=original/"ubuntu-cameras.tar.gz"
    with tarfile.open(origin) as archive:
        archive.extractall(live,filter="data")
    evidence=work/"evidence"
    evidence.mkdir()
    result=measure(live,live,previous/"kit",previous/"source",evidence/"analysis")
    first=read(original/"analysis/results.json")
    assert len(result["games"])==6 and result["games"]==first["games"]
    for path in (evidence/"analysis").glob("*.json"):
        if path.name!="results.json":
            assert read(path)==read(original/"analysis"/path.name),path.name
    suite=(original/"installed-tests.txt").read_text()
    assert "Ran 917 tests " in suite and suite.rstrip().endswith("OK") and "skipped" not in suite
    with origin.open("rb") as stream:
        digest=file_digest(stream,"sha256").hexdigest()
    save(evidence/"source-run.json",dict(original=read(original/"workflow.json"),raw_camera_sha256=digest,
                                         original_fresh_pass=first["fresh_pass"],original_game_records_match=True))
    assert result["clean"] and result["fresh_pass"] and result["clock_win"]

if __name__=="__main__":
    recheck(*(Path(s).resolve() for s in sys.argv[1:]))
