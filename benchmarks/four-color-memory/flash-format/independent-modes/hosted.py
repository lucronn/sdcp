"""Download the three pinned participants and play one independent mode on native Ubuntu."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
from runpy import run_path
import sys
import tarfile
from urllib.request import urlopen

from play import run_case
from stage import HERE

BENCH = HERE.parents[2]
install = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
archive_group = run_path(str(HERE.parents[1]/"one-new-light/archive.py"))["archive_group"]


def hosted(case,root):
    evidence=root/"evidence"
    evidence.mkdir(parents=True)
    pins={"selected":HERE.parents[1]/"one-new-light/selection/release.json",
          "previous":HERE/"release.json","trial":HERE/"candidate.json"}
    packages={}
    for role,path in pins.items():
        packages[role]=root/role
        install(packages[role],notebook_release=json.loads(path.read_bytes()))
        (evidence/(role+"-stage.json")).write_bytes((packages[role]/"stage.json").read_bytes())
    offline=json.loads((HERE/"offline.json").read_bytes())
    url=f"https://github.com/lucronn/sdcp/releases/download/{offline['release']}/{offline['asset']}"
    with urlopen(url,timeout=60) as response:
        data=response.read()
    assert sha256(data).hexdigest()==offline["sha256"]
    cache=root/"offline"
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(cache,filter="data")
    run_case(case,root,packages["trial"]/"kit",cache,packages)
    archive_group(root,evidence/(case+".tar.xz"),[case+"-"+role for role in pins])
    (evidence/"system.json").write_text(json.dumps(dict(platform=platform.platform(),python=sys.version),indent=2)+"\n")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case",choices=("easy","hard","wide-easy","wide-hard"))
    cli.add_argument("root",type=Path)
    args=cli.parse_args()
    hosted(args.case,args.root.resolve())
