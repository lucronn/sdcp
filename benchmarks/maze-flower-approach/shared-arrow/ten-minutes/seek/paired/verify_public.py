"""Use the ordinary public restore command on a clean cache and check its downloaded members."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

from measure import CASES, HERE, read, save


def verify(case, work):
    study,host,day=CASES[case]
    label=host+"-"+day
    manifest=read(study/"compact-archives.json")
    expected=read(study/(label+".json"))
    roles=manifest["pairs"][label]
    trial=roles["trial-decisions.zst"]
    virtual=manifest["virtual"][trial]
    assets=work/"assets"
    subprocess.run([sys.executable,study/"restore.py",host,day,assets,work/"replayed"],check=True)
    folders={p.name for p in assets.iterdir()}
    members={roles["parent-decisions.zst"],roles["practice-records.tar.gz"],virtual["patch"]}
    if folders != members|{trial}:
        raise ValueError("The default restore did not use the expected compact members")
    with (assets/trial).open("rb") as source:
        if file_digest(source,"sha256").hexdigest()!=virtual["sha256"] or (assets/trial).stat().st_size!=virtual["bytes"]:
            raise ValueError("Different trial camera")
    if read(work/"replayed/evidence/score.json")!=expected:
        raise ValueError("Different original score")
    result=dict(case=case,downloaded=sorted(members),materialized=trial,sha256=virtual["sha256"],
                downloaded_bytes=sum((assets/n).stat().st_size for n in members),
                decisions={r:p["matched_actions"] for r,p in expected["players"].items()})
    save(work/"public.json",result)
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case",choices=CASES)
    cli.add_argument("work",type=Path)
    a=cli.parse_args()
    print(json.dumps(verify(a.case,a.work.resolve()),indent=2))
