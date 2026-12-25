"""Run the two frozen notebooks with the original and longer printed button names."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
SELECTED = BENCH / "four-color-memory/four-sampled-colors/recurring-readings"
sys.path.insert(0, str(SELECTED))
from play_fresh import REFERENCE, cache, labels, read, stage
import audit_camera


def prepare(root, kit, offline):
    board = root / "board"
    stage("easy", kit, board, offline, viewport=[1512,982])
    return board


def relabel(board):
    registry = board / "games.json"
    info = read(registry)
    game = info["games"]["memory"]
    html = board / "assets" / game["entry"]
    content = html.read_text()
    for before,after in (("Easy Mode","Open Field Mode"),("Hard Mode","Quiet Lake Mode")):
        old = ">" + before + "</button>"
        if content.count(old) != 1:
            raise ValueError("Unexpected visible game labels")
        content = content.replace(old, ">" + after + "</button>")
    html.write_text(content)
    assert game["controls"].count("Easy Mode") == 1
    game["controls"] = game["controls"].replace("Easy Mode", "Open Field Mode")
    registry.write_text(json.dumps(info,indent=2)+"\n")


def run(root, kit, previous, trial, offline):
    root.mkdir(parents=True)
    if offline is None:
        offline = root / "offline"
        cache(offline)
    packages = {"previous":previous, "trial":trial}
    pins = {"previous":read(SELECTED / "release.json"), "trial":read(HERE / "candidate.json")}
    for role, package in packages.items():
        assert sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest() == pins[role]["notebook"]
    for case,order in (("renamed",("previous","trial")),("original",("trial","previous"))):
        board = prepare(root/case,kit,offline)
        if case == "renamed":
            relabel(board)
        for role in order:
            package = packages[role]
            source = package / ("installed" if (package/"installed").is_dir() else "source")
            folder = root/case/role
            cmd = [sys.executable, BENCH/"unfamiliar-paddle/play.py",source,board,package/"sdcp-contest.ipynb",folder,
                   "memory","--minutes",".5","--day","2029-06-09","--seed-salt","printed-control-words"]
            with folder.with_suffix(".log").open("wb") as log:
                subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
            print(case,role,flush=True)


def score(root, output):
    titles = labels() | read(REFERENCE.parents[1]/"headings.json") | read(SELECTED.parent/"headings.json") | read(REFERENCE/"full-headings.json")
    pins = {"previous":read(SELECTED / "release.json"), "trial":read(HERE / "candidate.json")}
    result = {}
    for case in ("renamed","original"):
        roles = {}
        for role in pins:
            folder = root/case/role
            controls = read(root/case/"board/games.json")["games"]["memory"]["controls"]
            # The oracle knows which visible label the fixture placed on each side.
            # Its existing menu boxes and flash/echo checks operate on camera pixels.
            with patch.object(audit_camera,"controls_for",return_value=controls):
                score = audit_camera.registered_case(folder,"easy",role,titles,pins)
            turns = [json.loads(s) for s in (folder/"turns.jsonl").read_bytes().splitlines()]
            practice = read(folder/"practice.json")
            roles[role] = dict(rounds=score["completed"],decisions=score["decisions"],pictures=score["frames"],
                               first_reply=turns[0]["tool"],first_point=turns[0]["params"],
                               first_reply_ms=turns[0]["relay_ms"],visible_instruction=controls,
                               clicks=sum(t["tool"]=="click" for t in turns),seed=score["seed"],opening=score["opening"],
                               errors={k:practice[k] for k in ("refused","dropped","agent_errors")},camera=score)
        assert len({(r["seed"],r["opening"]) for r in roles.values()})==1
        result[case]=roles
    output.write_text(json.dumps(result,indent=2)+"\n")
    print({case:{role:(row["rounds"],row["first_reply"],row["pictures"]) for role,row in pair.items()} for case,pair in result.items()})


if __name__ == "__main__":
    paths = [Path(arg).resolve() for arg in sys.argv[2:]]
    if sys.argv[1]=="run":
        run(*paths, **({"offline":None} if len(paths)==4 else {}))
    elif sys.argv[1]=="score":
        score(*paths)
    else:
        raise SystemExit("Use run or score")
