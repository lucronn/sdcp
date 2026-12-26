"""Measure original live image differences and both notebooks' replies on each exact recording."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_bytes())

def compare(live, selected, trial, sdk, output):
    output.mkdir()
    games = {role:live/f"3-click-{role}/game" for role in ("selected","trial")}
    ledgers = [[json.loads(l) for l in (game/"turns.jsonl").read_text().splitlines()] for game in games.values()]
    differences = []
    for a,b in zip(*ledgers,strict=True):
        assert (a["frame"],a["tool"],a["params"])==(b["frame"],b["tool"],b["params"])
        if a["image_sha256"]==b["image_sha256"]:
            continue
        images = [np.array(Image.open(game/"pictures"/(t["image_sha256"]+".jpg")).convert("RGB"),dtype=np.int16)
                  for game,t in zip(games.values(),(a,b),strict=True)]
        delta = np.abs(images[0]-images[1])
        ys,xs = np.nonzero(delta.max(axis=2))
        differences.append(dict(frame=a["frame"],seconds=a["seconds"],changed_pixels=len(ys),
                                max_channel_delta=int(delta.max()),bounds=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]))
    sys.path[:0] = [str(sdk),str(trial/"installed")]
    suite = run_path(str(HERE.parents[1]/"submission-output/episode-boundaries/rehearse.py"))
    replies = {}
    for role,pkg in (("selected",selected),("trial",trial)):
        book = pkg/"sdcp-contest.ipynb"
        pin = read(HERE/"release.json") if role=="selected" else read(HERE/"builds.json")["trial"]
        assert sha256(book.read_bytes()).hexdigest()==pin["notebook"]
        with suite["server"](pkg/"installed",sdk,book,output/role) as (client,_):
            for original,game in games.items():
                _,folder,n = next(suite["episodes"](game))
                key = role+"-on-"+original
                with gzip.open(output/(key+".jsonl.gz"),"wt") as log:
                    _, counts = suite["play"](client,(folder,n),log)
                replies[key] = dict(turns=counts["turns"],matching_original=counts["matches_live"])
    (output/"click-diagnostic.json").write_text(json.dumps(dict(live_differences=differences,replays=replies),indent=2)+"\n")
    assert all(r["matching_original"]==r["turns"]==149 for r in replies.values())

if __name__ == "__main__":
    compare(*(Path(s).resolve() for s in sys.argv[1:]))
