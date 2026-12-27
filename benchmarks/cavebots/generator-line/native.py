"""Rebuild the same notebooks on Ubuntu and independently play the three registered pairs."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from urllib.request import urlopen

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
OPENING=HERE.parent/"first-visible-offer/opening"


def run(*args,**kwargs):
    subprocess.run([sys.executable,*args],check=True,**kwargs)


def main(root, *, full_september=False):
    sel=root/"parent-package"
    prepare=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    selected_pin=json.loads((HERE.parent/"sampled-block-votes/dig-rows/nearby/package.json").read_bytes())
    prepare(sel,notebook_release={**selected_pin,"release":"nearby-cave-dig"})
    source,kit=sel/"source",sel/"kit"
    selected=sel/"sdcp-contest.ipynb"
    cell,=["".join(c["source"]) for c in json.loads(selected.read_bytes())["cells"] if c["id"]=="native-helpers"]
    run("-c",cell+"\nassert len(results)==7 and all(results.values())",cwd=source)
    sys.path.insert(0,str(OPENING))
    restore=run_path(str(OPENING/"receipts.py"))["restore"]
    controls=root/"calibration"
    restore(OPENING/"mac-receipts.tar.zst",controls)
    pins=json.loads((HERE/"packages.json").read_bytes())
    if full_september:
        package = root / "packages/scheduled"
        result = subprocess.check_output([sys.executable, HERE/"build.py", source,
            controls/"later/cave_build_offer-388.jpg", selected, "scheduled", package])
        assert json.loads(result) == pins["scheduled"]
        for role, book in (("selected",selected),("trial",package/"sdcp-contest.ipynb")):
            run(HERE/"play.py",source,kit,book,root/"full-september"/role,"full-september")
        run(HERE/"receipts.py",root,root/"linux-full-september.tar.zst","full-september")
        return
    base_book=root/"first-visible.ipynb"
    with urlopen("https://github.com/lucronn/sdcp/releases/download/first-visible-cave-offer/sdcp-contest.ipynb",timeout=90) as response:
        base_book.write_bytes(response.read())
    run(OPENING/"build.py",base_book,root/"window-books")
    later=root/"window-books/later.ipynb"
    for group,parent in (("later",later),("scheduled",selected)):
        package=root/"packages"/group
        result=subprocess.check_output([sys.executable,HERE/"build.py",source,controls/"later/cave_build_offer-388.jpg",parent,group,package])
        assert json.loads(result)==pins[group]
    with (root/"optical.json").open("w") as out:
        run(HERE/"check_reader.py",source,kit,controls/"later",root/"packages/scheduled",stdout=out)
    for case,group,parent in (("april","later",later),("july","scheduled",selected),("august","scheduled",selected)):
        roles=(("parent" if case=="april" else "selected",parent),("trial",root/"packages"/group/"sdcp-contest.ipynb"))
        for name,book in (reversed(roles) if case=="august" else roles):
            run(HERE/"play.py",source,kit,book,root/case/name,case)
    with (root/"tests.txt").open("w") as out:
        run(HERE/"regressions.py","scheduled",root/"july/trial",source,kit,stdout=out,stderr=subprocess.STDOUT)
    run(HERE/"receipts.py",root,root/"linux-games.tar.zst","april","july","august")


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--full-september",action="store_true")
    args=parser.parse_args()
    main(args.output.resolve(),full_september=args.full_september)
