"""Play the three disputed games with the frozen corroborated-opening notebook."""
from pathlib import Path
from contextlib import redirect_stdout
import json,sys
from native import HERE
from trials import trials
from score import audit
from audit import templates

CASES=(("may21","2031-05-21","painted-launch-may21-v1",("revised","parent")),
       ("april30","2031-04-30","painted-course-april30-v1",("parent","revised")),
       ("may9","2031-05-09","painted-launch-may9-v1",("parent","revised")))


def mac(root, previous, trial, calibration, sdk, play=True):
    if play:
        with redirect_stdout(sys.stderr):
            trials(root,previous,trial,CASES,study=HERE)
    return audit(root,sdk,templates(calibration),CASES)


if __name__=="__main__":
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    for name in ("root","previous","trial","calibration","sdk"):
        p.add_argument(name,type=Path)
    p.add_argument("--recount",action="store_true")
    a=p.parse_args()
    print(json.dumps(mac(a.root,a.previous,a.trial,a.calibration,a.sdk,play=not a.recount),indent=2))
