"""Restore a release recording, check its digest, and recount each arrow from the original pictures."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
from pathlib import Path
from runpy import run_path
import json
import tarfile

from experiment import HERE, read, score


def camera_coverage(game):
    inspect=run_path(str(HERE.parents[1]/"mixed-practice-roster/complete-camera/coverage.py"))["inspect"]
    coverage,=inspect(game).values()
    # The paired scorer already checks recent pictures. Check every picture delivered late too.
    for line in (game/"camera-requests.jsonl").read_bytes().splitlines():
        for _,key in json.loads(line)["history"]:
            if sha256((game/"pictures"/(key+".jpg")).read_bytes()).hexdigest()!=key:
                raise ValueError("An archived history picture differs from the original")
    return coverage


def recount(host, case, cache, work, kit=None, source=None):
    work.mkdir(parents=True,exist_ok=False)
    cache.mkdir(parents=True,exist_ok=True)
    bench=HERE.parents[1]
    if kit is None:
        selected=work/"selected"
        stage=run_path(str(bench/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
        stage(selected,notebook_release=read(HERE/"release.json"))
        kit,source=selected/"kit",selected/"source"
    pins=read(HERE/"archives.json")
    name=f"{host}-{case}.tar.gz"
    fetch=run_path(str(bench/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    archive=fetch(cache,pins["release"],name,pins["files"])
    live=work/"games"
    with tarfile.open(archive) as game:
        game.extractall(live,filter="data")
    expected=read(HERE/(host+".json"))[case]
    result=score(live,case,kit,source,work/"score")
    if result!=expected["result"]:
        raise ValueError("The reconstructed game result differs")
    for role in ("selected","trial"):
        if camera_coverage(live/f"{case}-{role}"/"game")!=expected["camera_coverage"][role]:
            raise ValueError("The reconstructed recent and history records differ")
        with (work/"score"/(role+"-swaps.json")).open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=expected["move_records"][role]:
                raise ValueError("The reconstructed move record differs")
    print("Reproduced both camera scores and both original move records.")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("host",choices=("mac","ubuntu"))
    cli.add_argument("case", choices=("development","gap","tile"))
    for name in ("cache","work"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    cli.add_argument("--kit",type=lambda p:Path(p).resolve())
    cli.add_argument("--source",type=lambda p:Path(p).resolve())
    args=cli.parse_args()
    if bool(args.kit)!=bool(args.source):
        cli.error("Provide both --kit and --source for a previously staged organizer.")
    if args.host=="ubuntu" and args.case=="development":
        cli.error("The development game was run on the Mac.")
    recount(**vars(args))
