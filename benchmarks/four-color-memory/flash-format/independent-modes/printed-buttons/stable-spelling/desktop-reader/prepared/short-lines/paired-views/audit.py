"""Recompute the camera and first-turn results directly from the released archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUN = run_path(str(HERE.parent/"run.py"))
rematches = run_path(str(HERE.parent/"rematches.py"))
summarize = rematches["summarize"]
read = RUN["games"].read
ROLES = ("previous","trial")
MODES = ("serif","repeat-a","repeat-b","repeat-c","serif-duplicate")


def audit(archives):
    rows = []
    for mode in MODES:
        case = "serif" if mode.startswith("repeat-") else mode
        path = archives / (mode+".tar.gz")
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with tarfile.open(path) as bundle:
                bundle.extractall(root,filter="data")
            score = root/"rescored.json"
            RUN["games"].score(root,score,only=case,fixtures=RUN["contest_check"].CASES,
                              builds=RUN["builds"](HERE), headings=read(RUN["OPTICS"]/"headings.json"))
            scores = read(score)[case]
            machine = read(archives/(mode+"-machine.json"))
            assert machine["mode"]==mode and machine["order"]==(
                ["trial","previous"] if mode in ("repeat-a","repeat-c","serif-duplicate") else ["previous","trial"])
            for role in ROLES:
                folder = root/case/role
                for picture in (folder/"pictures").glob("*.jpg"):
                    assert picture.stem==sha256(picture.read_bytes()).hexdigest()
                rematches["check_original"](scores[role],read(archives/(mode+"-games.json"))[case][role])
            pair = {r:dict(**summarize(scores[r], root/case/r),clicks=scores[r]["clicks"],
                           decisions=scores[r]["decisions"]) for r in ROLES}
            assert scores["previous"]["opening"]==scores["trial"]["opening"]
            rows.append(dict(mode=mode, host=machine, seed=scores["trial"]["seed"],
                             opening=scores["trial"]["opening"],archive=sha256(path.read_bytes()).hexdigest(), **pair))
    assert len({(r["seed"],r["opening"]) for r in rows[:4]})==1
    counts = {role:sum(p[role]["complete_game"] for p in rows[:4]) for role in ROLES}
    latency = {role:round(median(p[role]["first_ms"] for p in rows[:4]),3) for role in ROLES}
    duplicate = all(rows[-1][r]["clicks"]==0 for r in ROLES)
    measures = {k:read(HERE/(k+"-readings.json")) for k in ("mac","ubuntu")}
    agree=all(m["identical"] and m["all_overlap"] and all(m["panel_checks"].values()) for m in measures.values())
    return dict(pairs=rows,complete_games=counts,median_first_ms=latency,duplicate_withheld=duplicate,
                same_opening_click=all(p["previous"]["first_control"]==p["trial"]["first_control"]=="click"
                        and p["previous"]["first_point"]==p["trial"]["first_point"] for p in rows[:4]),
                all_pictures={role:sum(r[role]["pictures"]==596 for r in rows[:4]) for role in ROLES},
                six_round_games={role:sum(r[role]["rounds"]==6 for r in rows[:4]) for role in ROLES},
                reading_checks=agree,ubuntu_timing_pass=measures["ubuntu"]["reduction"]>=.20,
                game_check=counts["trial"]>=3 and counts["trial"]>counts["previous"] and duplicate)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    args.output.write_text(json.dumps(audit(args.archives),indent=2)+"\n")
