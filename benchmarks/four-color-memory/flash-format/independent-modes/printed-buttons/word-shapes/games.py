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


ORIGINAL = (1512, 982, "2029-06-09", "printed-control-words")
TRANSFER = (1600, 1000, "2029-07-21", "printed-word-transfer")
CASES = {
    "renamed": (("Open Field Mode","Quiet Lake Mode"), ORIGINAL),
    "original": (None, ORIGINAL),
    "transfer": (("Calm Lake Mode","Deep River Mode"), TRANSFER),
    "duplicate": (("Open Field Mode","Open Field Mode"), ORIGINAL),
    "new-transfer": (("Open Plain Mode","Swift Pool Mode"), (1560,990,"2029-09-12","per-word-print")),
}


def participants(followup, per_word=False):
    first = HERE/"candidate.json"
    if per_word:
        return {"previous":read(HERE/"other-button/candidate.json"), "trial":read(HERE/"other-button/per-word/candidate.json")}
    if followup:
        return {"previous":read(first), "trial":read(HERE/"other-button/candidate.json")}
    return {"previous":read(SELECTED/"release.json"), "trial":read(first)}


def cases_for(followup, per_word):
    if per_word:
        return ("renamed","original","new-transfer","duplicate")
    return ("renamed","original","transfer","duplicate") if followup else ("renamed","original")


def relabel(board, names):
    registry = board / "games.json"
    info = read(registry)
    game = info["games"]["memory"]
    html = board / "assets" / game["entry"]
    content = html.read_text()
    for before,after in zip(("Easy Mode","Hard Mode"),names,strict=True):
        old = ">" + before + "</button>"
        if content.count(old) != 1:
            raise ValueError("Unexpected visible game labels")
        content = content.replace(old, ">" + after + "</button>")
    html.write_text(content)
    assert game["controls"].count("Easy Mode") == 1
    game["controls"] = game["controls"].replace("Easy Mode", names[0])
    registry.write_text(json.dumps(info,indent=2)+"\n")


def run(root, kit, previous, trial, offline, *, followup=False, per_word=False, only=None, fixtures=None, builds=None, prepare_board=None):
    root.mkdir(parents=True)
    if offline is None:
        offline = root / "offline"
        cache(offline)
    packages = {"previous":previous, "trial":trial}
    pins = participants(followup,per_word) if builds is None else builds
    for role, package in packages.items():
        assert sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest() == pins[role]["notebook"]
    catalog = CASES if fixtures is None else fixtures
    cases = cases_for(followup,per_word) if fixtures is None else fixtures.keys()
    for i,case in enumerate(cases):
        if only is not None and case != only:
            continue
        names,(width,height,day,salt) = catalog[case]
        board = root/case/"board"
        stage("easy",kit,board,offline,viewport=[width,height])
        if names:
            relabel(board,names)
        if prepare_board:
            prepare_board(board)
        order = ("trial","previous") if i % 2 else ("previous","trial")
        for role in order:
            package = packages[role]
            source = package / ("installed" if (package/"installed").is_dir() else "source")
            folder = root/case/role
            cmd = [sys.executable, BENCH/"unfamiliar-paddle/play.py",source,board,package/"sdcp-contest.ipynb",folder,
                   "memory","--minutes",".5","--day",day,"--seed-salt",salt]
            with folder.with_suffix(".log").open("wb") as log:
                subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
            print(case,role,flush=True)


def score(root, output, *, followup=False, per_word=False, only=None, fixtures=None, builds=None, headings=None, kit=None):
    serialize = None
    if kit is not None:
        sys.path.insert(0,str(kit.resolve()))
        try:
            from kaggle_evaluation.core.relay import Client
        finally:
            sys.path.pop(0)
        serialize = Client().serialize_request
    titles = labels() | read(REFERENCE.parents[1]/"headings.json") | read(SELECTED.parent/"headings.json") | read(REFERENCE/"full-headings.json")
    if per_word:
        titles.update(read(HERE/"other-button/per-word/scoring-headings.json"))
    if headings:
        titles.update(headings)
    pins = participants(followup,per_word) if builds is None else builds
    catalog = CASES if fixtures is None else fixtures
    cases = cases_for(followup,per_word) if fixtures is None else fixtures.keys()
    result = {}
    for case in cases:
        if only is not None and case != only:
            continue
        roles = {}
        controls = audit_camera.controls_for("easy")
        names, _ = catalog[case]
        if names:
            controls = controls.replace("Easy Mode", names[0])
        for role in pins:
            folder = root/case/role
            # The oracle knows which visible label the fixture placed on each side.
            # Its existing menu boxes and flash/echo checks operate on camera pixels.
            with patch.object(audit_camera,"controls_for",return_value=controls):
                score = audit_camera.registered_case(folder,"easy",role,titles,pins,serialize=serialize)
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
    if sys.argv[1] in ("run", "run-followup", "run-per-word"):
        run(*paths, **({"offline":None} if len(paths)==4 else {}), followup=sys.argv[1]=="run-followup", per_word=sys.argv[1]=="run-per-word")
    elif sys.argv[1] in ("score", "score-followup", "score-per-word"):
        score(*paths, followup=sys.argv[1]=="score-followup", per_word=sys.argv[1]=="score-per-word")
    else:
        raise SystemExit("Use run or score")
