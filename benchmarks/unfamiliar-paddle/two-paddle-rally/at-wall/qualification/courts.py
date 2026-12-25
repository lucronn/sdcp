"""Run the frozen contestants on a reflected court with the original input code."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RALLY = HERE.parents[1]
PADDLE = RALLY.parent
PINS = json.loads((HERE/"releases.json").read_bytes())
CASES = ("mirrored", "mirrored-inverted")
CONTROLS = "Use the up and down arrow keys to move the left paddle. Use W and S to move the right paddle up and down."


def prepare(kit, assets, root, name):
    original = json.loads((PADDLE/"protocol.json").read_bytes())["fixtures"]["court_b"]["sha256"]
    folder = root/("kit-"+name)
    run_path(str(PADDLE/"prepare.py"))["prepare"](kit,folder,assets)
    path = folder/"assets/pong.html"
    source = path.read_bytes()
    assert sha256(source).hexdigest() == original
    css = "canvas { transform: scaleX(-1); }"
    if name == "mirrored-inverted":
        css += " body { background: white; } canvas { filter: invert(1); }"
    assert source.count(b"</style>") == 1
    modified = source.replace(b"</style>", css.encode()+b"\n  </style>")
    assert source[source.index(b"<script>"):] == modified[modified.index(b"<script>"):]
    path.write_bytes(modified)
    registry = folder/"games.json"
    settings = json.loads(registry.read_bytes())
    settings["default_viewport"] = [960,680]
    settings["games"]["court_b"].update(
        controls=CONTROLS,
        description="Use both paddles to keep the ball in play. Return it at each end of the court.")
    registry.write_text(json.dumps(settings)+"\n")
    return dict(original_html=original, rendered_html=sha256(modified).hexdigest(),
                original_script=sha256(source[source.index(b"<script>"):]).hexdigest(),
                registry=sha256(registry.read_bytes()).hexdigest())


def play(root, kit, source, selected, trial, assets, cases, *, workers=None):
    books = {"selected":selected,"trial":trial}
    for role,path in books.items():
        assert sha256(path.read_bytes()).hexdigest() == PINS[role]["notebook"]
    root.mkdir(parents=True)
    prepared = {case:prepare(kit,assets,root,case) for case in cases}
    (root/"fixtures.json").write_text(json.dumps(prepared,indent=2)+"\n")
    def one(job):
        case,role=job
        label=case+"-"+role
        with (root/(label+".log")).open("x") as log:
            subprocess.run([sys.executable,PADDLE/"play.py",source,root/("kit-"+case),books[role],
                            root/label,"court_b","--day","2028-04-22","--minutes","1","--seed-salt",
                            "mirrored-court-selection","--profile-decisions"],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
    with ThreadPoolExecutor(max_workers=workers or len(books)*len(cases)) as pool:
        list(pool.map(one,[(case,role) for case in cases for role in books]))


def audit(root, cases):
    score=run_path(str(RALLY/"audit.py"))["score"]
    result={}
    for case in cases:
        pair={}
        for role,pins in PINS.items():
            folder=root/(case+"-"+role)
            first=json.loads((folder/"pictures.json").read_bytes())[0]["info"]
            assert first["controls"]==CONTROLS
            pair[role]=score(folder,pins["notebook"],dark_ink=case=="mirrored-inverted")
        a,b=pair.values()
        assert a["opening"]==b["opening"] and a["seed"]==b["seed"] and a["viewport"]==b["viewport"]==(960,680)
        pair["passed"]=(a["complete"] and b["complete"] and b["longest"]>=max(4,a["longest"]+1)
                        and b["passes"]<a["passes"])
        result[case]=pair
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_subparsers(dest="mode",required=True)
    run=modes.add_parser("play")
    for arg in ("root","kit","source","selected","trial"):run.add_argument(arg,type=Path)
    run.add_argument("--assets",type=Path)
    check=modes.add_parser("audit")
    check.add_argument("root",type=Path)
    check.add_argument("output",type=Path)
    for sub in (run,check):sub.add_argument("--cases",nargs="+",choices=CASES,default=CASES)
    a=p.parse_args()
    if a.mode=="play":
        play(a.root,a.kit,a.source,a.selected,a.trial,a.assets,a.cases)
    else:
        a.output.write_text(json.dumps(audit(a.root,a.cases),indent=2)+"\n")
