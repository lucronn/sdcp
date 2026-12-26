"""Pack and recount the new Mac cameras from an independently extracted release."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import tarfile
from hashlib import file_digest

from older_flights import run as old_flights
from score_pairs import audit
from trials import CASES,HERE,STUDY,load


def check(bundle, calibration, earlier, sdk, root=None):
    results = {}
    if root is not None:
        names = {f"{name}-{role}" for name,*_ in CASES for role in ("parent","revised")}
        names.update(name+"-revised" for name in load(HERE/"older-scores.json"))
        names.add("second-gap/may21")
        results["packed"] = run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](
            root,bundle,names)
    with TemporaryDirectory() as temp,tarfile.open(bundle) as archive:
        restored = Path(temp)
        archive.extractall(restored,filter="data")
        if audit(restored,calibration,sdk) != load(HERE/"results.json"):
            raise ValueError("Recounted painted courses differ")
        if old_flights(restored,restored,earlier,sdk,None) != load(HERE/"older-scores.json"):
            raise ValueError("Recounted earlier courses differ")
        measure = run_path(str(HERE/"second-gap/measure.py"))["measure"]
        if measure(restored,sdk,calibration) != load(HERE/"second-gap/results.json"):
            raise ValueError("Recounted pilot differs")
    with bundle.open("rb") as stream:
        results.update(bytes=bundle.stat().st_size,sha256=file_digest(stream,"sha256").hexdigest(),restored=True)
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("bundle","calibration","earlier","sdk"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--root",type=Path,help="Pack these original cameras before recounting")
    print(json.dumps(check(**vars(cli.parse_args())),indent=2))
