"""Run the frozen notebook pair on a labeled, mislabeled or rewired Pong court."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PADDLE = HERE.parents[2]
PINS = json.loads((HERE/"pins.json").read_bytes())
PRIOR = HERE.parent/"qualification"
CASES = ("correct","exchanged","handoff","late")


def rewire(path, updates):
    source = path.read_text()
    before, handlers = source.split("// listen to keyboard events to move the paddles")
    state = """
let keyUpdates = null;
let exchanged = false;
"""
    tick = """
  if (keyUpdates !== null && !exchanged && ++keyUpdates === 300) {
    exchanged = true;
    leftPaddle.dy = rightPaddle.dy = 0;
    document.body.classList.add('controllers-changed');
  }
"""
    marker = """
body::after { content: ''; position: fixed; left: 4px; top: 4px; width: 16px; height: 16px; background: #00b050; }
body.controllers-changed::after { background: #d030a0; }
"""
    assert before.count("function loop() {") == before.count("// move paddles by their velocity") == 1
    before = before.replace("function loop() {", state+"\nfunction loop() {")
    before = before.replace("// move paddles by their velocity", tick.replace("=== 300",f"=== {updates}")+"\n  // move paddles by their velocity")
    before = before.replace("</style>", marker+"\n</style>")
    assert handlers.count("rightPaddle.dy") == handlers.count("leftPaddle.dy") == 3
    handlers = handlers.replace("rightPaddle.dy", "arrows.dy").replace("leftPaddle.dy", "letters.dy")
    roles = "\n  const arrows = exchanged ? leftPaddle : rightPaddle;\n  const letters = exchanged ? rightPaddle : leftPaddle;"
    for event in ("keydown","keyup"):
        opening = f"document.addEventListener('{event}', function(e) {{"
        assert handlers.count(opening) == 1
        changed = opening + roles
        if event == "keydown":
            changed += "\n  if (keyUpdates === null) keyUpdates = 0;"
        handlers = handlers.replace(opening, changed)
    path.write_text(before+"// listen to keyboard events to move the paddles"+handlers)


def prepare(kit, assets, root):
    prior = run_path(str(PRIOR/"courts.py"))
    meta = prior["prepare"](kit,assets,root,"mirrored-inverted")
    base = root/"kit-correct"
    (root/"kit-mirrored-inverted").rename(base)
    sys.path.insert(0,str(PRIOR))
    from control_labels import exchanged_controls
    for case in ("exchanged","handoff","late"):
        target = root/("kit-"+case)
        shutil.copytree(base,target)
        if case == "exchanged":
            registry = target/"games.json"
            config = json.loads(registry.read_bytes())
            config["games"]["court_b"]["controls"] = exchanged_controls()
            registry.write_text(json.dumps(config)+"\n")
        else:
            rewire(target/"assets/pong.html",460 if case=="late" else 300)
    for case in CASES:
        t = root/("kit-"+case)
        meta[case] = {path:sha256((t/path).read_bytes()).hexdigest() for path in ("assets/pong.html","games.json")}
    assert meta["correct"]["assets/pong.html"] == meta["exchanged"]["assets/pong.html"]
    assert meta["correct"]["games.json"] == meta["handoff"]["games.json"]
    (root/"fixtures.json").write_text(json.dumps(meta,indent=2)+"\n")


def play(root, kit, project, selected, trial, assets, cases, workers, pins=PINS):
    books = dict(selected=selected, trial=trial)
    for role,book in books.items():
        assert sha256(book.read_bytes()).hexdigest() == pins[role]
    root.mkdir()
    prepare(kit,assets,root)
    def one(job):
        case,role = job
        name = case+"-"+role
        date,salt = ("2028-06-17","paddle-controller-handoff") if case=="handoff" else ("2028-04-22","mirrored-court-selection")
        if case=="late":
            date,salt="2029-01-13","paddle-later-handoff"
        with (root/(name+".log")).open("x") as log:
            subprocess.run([sys.executable,PADDLE/"play.py",project,root/("kit-"+case),books[role],root/name,"court_b",
                            "--minutes","1","--seed-salt",salt,"--day",date,"--profile-decisions"],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one,[(case,role) for case in cases for role in books]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("root","kit","project","selected","trial"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--assets",type=Path)
    cli.add_argument("--cases",nargs="+",choices=CASES,default=CASES[:3])
    cli.add_argument("--steady",action="store_true")
    cli.add_argument("--workers",type=int,default=2)
    a=cli.parse_args()
    pins = json.loads((HERE/"steady/pins.json").read_bytes()) if a.steady else PINS
    play(a.root,a.kit,a.project,a.selected,a.trial,a.assets,a.cases,a.workers,pins)
