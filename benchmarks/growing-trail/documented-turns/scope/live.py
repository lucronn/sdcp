"""Play both notebooks under the camera-only brief, then a corrected timed game using the reassigned letters."""
from argparse import ArgumentParser
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from play import play

CAMERA="Move the camera with the arrow keys. Turn the moving chain."

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("sdk","previous","corrected","asset","output"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    a.output.mkdir(parents=True)
    (a.output/"evidence").mkdir()
    for role,package,release in (("candidate",a.previous,HERE.parent/"release.json"),
                                 ("scoped",a.corrected,HERE/"release.json")):
        play(a.output,a.sdk,package,role,"fresh-tall","arrows",a.asset,
             release=release,seconds=12,controls=CAMERA)
    play(a.output,a.sdk,a.corrected,"scoped","fresh-tall","sentences",a.asset,release=HERE/"release.json")
