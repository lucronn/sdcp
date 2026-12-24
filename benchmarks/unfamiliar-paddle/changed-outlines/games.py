"""Run two matched games through the ordinary notebook server and check their original cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from referee import from_run


def read(path):
    return json.loads(path.read_bytes())


def play(root, kit, source, parent, trial, *, pins=None, day="2028-08-04", seed_salt="changed-outlines"):
    if pins is None:
        pins = read(HERE/"builds.json")
    books = dict(parent=parent, trial=trial)
    for role,book in books.items():
        assert sha256(book.read_bytes()).hexdigest() == pins[role]["notebook"]
    root.mkdir()
    for game,order in (("court_a",("parent","trial")), ("court_b",("trial","parent"))):
        for role in order:
            name = game+"-"+role
            with (root/(name+".log")).open("wb") as log:
                subprocess.run([sys.executable,HERE.parent/"play.py",source,kit,books[role],root/name,game,
                                "--minutes",".5","--day",day,"--seed-salt",seed_salt,
                                "--profile-decisions"],stdout=log,stderr=subprocess.STDOUT,check=True)
            print(name, "finished", flush=True)


def audit(root, *, pins=None):
    if pins is None:
        pins = read(HERE/"builds.json")
    report = {}
    for game in ("court_a","court_b"):
        runs = {}
        for role in ("parent","trial"):
            folder = root/(game+"-"+role)
            practice = read(folder/"practice.json")
            official = read(folder/"gga_run_details.json")["per_game_results"][0]
            packets = read(folder/"pictures.json")
            turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
            assert practice["notebook_sha256"] == pins[role]["notebook"] and len(turns)==len(packets)
            assert practice["game_s"]==30 and official["status"]=="ok"
            assert not practice["agent_errors"] and not official["action_errors"]
            assert not {k for k in ("game_id","title","genre") if k in packets[0]["info"]}
            images,actions={},{}
            for turn,packet in zip(turns,packets,strict=True):
                assert turn["frame"]==packet["frame"] and turn["image_sha256"]==packet["image"]
                actions[turn["frame"]]=[turn["tool"],turn["params"]]
                for timestamp,key in packet["recent"]:
                    tick=round(20*timestamp)
                    assert images.setdefault(tick,key)==key
            court = from_run(folder,game)
            assert court["frames"]==len(images)
            runs[role]=dict(seed=practice["seed"], frames=images, actions=actions, referee=court,
                            replies=official["cadence_stats"]["replies"],pictures=len(images),
                            missing=sorted(set(range(4,600,4))-actions.keys()),
                            median_gateway_ms=median(r["relay_ms"] for r in turns))
        a,b=runs.values()
        assert a["seed"]==b["seed"]
        shared_frames=a["frames"].keys() & b["frames"].keys()
        shared_actions=a["actions"].keys() & b["actions"].keys()
        identical=sum(a["frames"][i]==b["frames"][i] for i in shared_frames)
        matching=sum(a["actions"][i]==b["actions"][i] for i in shared_actions)
        assert a["frames"][1]==b["frames"][1]
        passed=(set(shared_frames)==set(range(1,597)) and identical==596 and matching==149 and
                set(shared_actions)==set(range(4,600,4)) and a["referee"]==b["referee"] and
                a["replies"]==b["replies"]==149)
        report[game]=dict(matched_actions=matching, matched_pictures=identical, passed=passed,
                          runs={role:{key:value for key,value in details.items() if key not in ("frames","actions")}
                                for role,details in runs.items()})
    return report


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("root","kit","source","parent","trial","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    play(*(getattr(a,k).resolve() for k in ("root","kit","source","parent","trial")))
    a.output.write_text(json.dumps(audit(a.root),indent=2)+"\n")
