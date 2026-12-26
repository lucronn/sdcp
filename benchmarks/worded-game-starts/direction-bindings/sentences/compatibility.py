"""Compare the two releases' actual replies to identical game requests in both orders."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from runpy import run_path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
STUDY = BENCH / "submission-output/episode-boundaries"
PARENT = BENCH / "four-color-memory/four-sampled-colors/recurring-readings"


def audit(before, after, *, previous_release=PARENT, new_release=HERE):
    report = {}
    clock = (STUDY/"schedule.json").read_bytes()
    schedule = json.loads(clock)
    verifier = run_path(str(STUDY/"verify_ledgers.py"))["verify"]
    for name, folder, release in (("previous",before,previous_release),("new",after,new_release)):
        source = json.loads((release/"release.json").read_bytes())
        saved = json.loads((release/"hosted.json").read_bytes())
        run = json.loads((folder/"results.json").read_bytes())
        assert (run["release_sha256"], run["returned_sha256"]) == (source["notebook"], saved["returned_sha256"])
        assert run["status"] == "matched" and run["schedule_sha256"] == sha256(clock).hexdigest()
        report[name] = verifier(folder, STUDY/"schedule.json")
    comparisons = {}
    for order, cases in (("forward",schedule), ("reverse",schedule[::-1])):
        assert len(cases)==32
        rows = []
        for i, name in enumerate(cases,1):
            file = f"{order}-{i:02d}.jsonl.gz"
            same=0
            differences=[]
            with gzip.open(before/file,"rt") as l, gzip.open(after/file,"rt") as r:
                for a,b in zip(l,r,strict=True):
                    old,new = json.loads(a),json.loads(b)
                    assert old[:3] == new[:3]
                    if old[3] == new[3]:
                        same+=1
                    else:
                        differences.append(dict(frame=old[0],request=old[1],previous=old[3],new=new[3]))
            rows.append(dict(name=name, same=same, differences=differences))
        comparisons[order] = dict(same=sum(x["same"] for x in rows),
                                  different=sum(len(x["differences"]) for x in rows),episodes=rows)
    report["paired"] = comparisons
    return report


if __name__=="__main__":
    before, after, output = map(Path, sys.argv[1:])
    output.write_text(json.dumps(audit(before,after),indent=2)+"\n")
