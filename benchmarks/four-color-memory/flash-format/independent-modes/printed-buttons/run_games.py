"""Run a registered case through the organizer's normal notebook entry point."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
CASES = json.loads((HERE/"cases.json").read_bytes())
sys.path.insert(0,str(HERE.parent))
from stage import stage


def game(case, root, sdk, cache, packages, *, settings=None, minutes=.5):
    mode, viewport, date, salt, roles = CASES[case] if settings is None else settings
    kit = root/("kit-"+case)
    stage(mode,sdk,kit,cache,viewport=viewport)
    recorder = BENCH/"unfamiliar-paddle/play.py"
    for role in roles:
        package = packages[role]
        source = package/"installed" if (package/"installed").is_dir() else package/"source"
        target = root/(case+"-"+role)
        with target.with_suffix(".log").open("w") as log:
            subprocess.run([sys.executable,recorder,source,kit,package/"sdcp-contest.ipynb",target,
                            "memory","--day",date,"--seed-salt",salt,"--minutes",str(minutes)],
                           check=True,cwd=kit,stdout=log,stderr=subprocess.STDOUT)
        print(target.name,flush=True)


def hosted(case, root, *, settings=None, pins=None, minutes=.5):
    settings = CASES[case] if settings is None else settings
    if pins is None:
        pins = {"selected":BENCH/"four-color-memory/one-new-light/selection/release.json",
                "previous":HERE.parent/"candidate.json","trial":HERE/"candidate.json"}
    install = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    archive = run_path(str(BENCH/"four-color-memory/one-new-light/archive.py"))["archive_group"]
    evidence = root/"evidence"
    evidence.mkdir(parents=True)
    packages = {}
    for role in settings[4]:
        folder = root/role
        install(folder,notebook_release=json.loads(pins[role].read_bytes()))
        (evidence/(role+"-stage.json")).write_bytes((folder/"stage.json").read_bytes())
        packages[role] = folder
    offline = json.loads((HERE.parent/"offline.json").read_bytes())
    url = f"https://github.com/lucronn/sdcp/releases/download/{offline['release']}/{offline['asset']}"
    with urlopen(url,timeout=60) as response:
        data = response.read()
    assert sha256(data).hexdigest() == offline["sha256"]
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(root/"offline",filter="data")
    game(case,root,packages["trial"]/"kit",root/"offline",packages,settings=settings,minutes=minutes)
    archive(root,evidence/(case+".tar.xz"),[case+"-"+role for role in packages])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("--cases",choices=CASES,nargs="+",default=list(CASES))
    cli.add_argument("--parallel",type=int,default=1)
    cli.add_argument("--hosted",action="store_true")
    for arg in ("sdk","cache","selected","previous","trial"):
        cli.add_argument("--"+arg,type=Path)
    a=cli.parse_args()
    root=a.records.resolve()
    if a.hosted:
        case,=a.cases
        hosted(case,root)
    else:
        packages={role:getattr(a,role).resolve() for role in ("selected","previous","trial")}
        root.mkdir(exist_ok=True,parents=True)
        with ThreadPoolExecutor(max_workers=a.parallel) as pool:
            jobs=[pool.submit(game,case,root,a.sdk.resolve(),a.cache.resolve(),packages) for case in a.cases]
            for job in jobs:
                job.result()
