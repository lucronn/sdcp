"""Rebuild the pinned participant on Ubuntu and play the registered public maps."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from score import CASES, HERE, compare, read

BENCH = HERE.parents[1]
PARENT = HERE.parent / "sampled-block-votes/dig-rows/nearby"


def run(*args, **kwargs):
    subprocess.run([sys.executable,*args],check=True,**kwargs)


def run_native(root):
    selected,trial = root/"selected",root/"trial"
    pin = read(PARENT/"package.json")
    installer = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    installer["stage"](selected,notebook_release={**pin,"release":"nearby-cave-dig"},keep_source_archive=True)
    source,kit=selected/"source",selected/"kit"
    selected_book=selected/"sdcp-contest.ipynb"
    assert sha256(selected_book.read_bytes()).hexdigest()==pin["notebook"]
    compile_cell,=["".join(c["source"]) for c in read(selected_book)["cells"] if c.get("id")=="native-helpers"]
    run("-c",compile_cell+"\nassert len(results)==7 and all(results.values())",cwd=source)
    run(HERE/"build_offer.py",selected/"practice-source.tar.gz",kit,trial)
    assert read(trial/"package.json")==read(HERE/"package.json")
    for case,(day,salt,seconds) in CASES.items():
        first,second=("trial","selected") if case=="may" else ("selected","trial")
        folder=root/case
        folder.mkdir()
        for role in (first,second):
            book=(trial if role=="trial" else selected)/"sdcp-contest.ipynb"
            args=[BENCH/"unfamiliar-paddle/play.py",source,kit,book,folder/role,"cavebots","--published",
                  "--minutes",str(seconds/60),"--day",day,"--seed-salt",salt]
            if role==second:
                args.extend(["--reuse-camera",folder/first/"pictures"])
            run(*args)
        result=compare(folder/"selected",folder/"trial",source,case)
        (root/(case+".json")).write_text(json.dumps(result,indent=2)+"\n")
        # Preserve the full supplied camera and wire records, plus the independent
        # score witness photos. Shared original frames are stored once by tar.
        with (root/(case+"-games.tar.zst")).open("xb") as out:
            tar=subprocess.Popen(["tar","-c","-f","-","selected","trial"],cwd=folder,stdout=subprocess.PIPE)
            try:
                subprocess.run(["zstd","-8","--long=27","-c"],stdin=tar.stdout,stdout=out,check=True)
            finally:
                tar.stdout.close()
                if tar.wait():
                    raise RuntimeError("Could not pack both complete games")
    print("Completed three independent native comparisons.")


if __name__=="__main__":
    run_native(Path(sys.argv[1]).resolve())
