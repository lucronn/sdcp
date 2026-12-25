"""Check the same four head-to-head starts against their original organizer cameras."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUN = run_path(str(HERE/"run.py"))
ROLES = ("previous","trial")


def summarize(game, folder):
    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    pictures = json.loads((folder/"pictures.json").read_bytes())
    frames = [round(seconds*20) for packet in pictures for seconds,_ in packet["recent"]]
    recent_missing = sorted(set(range(1,597))-set(frames))
    camera = game["camera"]
    recovered = [h["frame"] for h in camera.get("history_only",[])]
    if camera.get("unverified_frames"):
        raise ValueError("Supply the organizer kit on PYTHONPATH to verify delayed pictures")
    missing = sorted(set(recent_missing)-set(recovered))
    assert len(frames)+len(recovered)==game["pictures"] and len(turns)==game["decisions"]
    assert sorted(frames)==frames and len(set(frames))==len(frames)
    assert turns[0]["frame"]==4 and all(t["frame"]==p["frame"] for t,p in zip(turns,pictures,strict=True))
    assert turns[0]["tool"]==game["first_reply"] and turns[0]["params"]==game["first_point"]
    assert turns[0]["relay_ms"]==game["first_reply_ms"]
    assert missing==game["camera"].get("missing_frames",[]) and not any(game["errors"].values())
    good = not missing and len(turns)==149 and turns[1]["frame"]==8 and (game["rounds"] or 0)>=3
    return dict(first_ms=game["first_reply_ms"], first_control=turns[0]["tool"], first_point=turns[0]["params"],
                next_decision=turns[1]["frame"], pictures=game["pictures"], recent_pictures=len(frames),
                history_frames=recovered, missing_frames=missing,
                rounds=game["rounds"], complete_game=good)


def check_original(current, published):
    """Historical archives counted only recent strips. The actual actions and clocks must match."""
    if current==published:
        return
    old,new=published["camera"],current["camera"]
    for key in published.keys()-{"camera","pictures","rounds"}:
        assert current[key]==published[key],key
    assert published["rounds"] is None and old["completed"] is None
    assert new["verified_requests"]==current["decisions"]
    assert new["recent_frames"]==published["pictures"]
    assert old["missing_decisions"]==new["missing_decisions"]
    assert sorted(new["missing_frames"]+[h["frame"] for h in new["history_only"]])==old["missing_frames"]
    assert current["pictures"]==published["pictures"]+len(new["history_only"])


def audit(first_archive, downloads):
    builds = RUN["builds"]()
    archive_hashes = {}
    rows = []
    for name in ("initial","repeat-a","repeat-b","repeat-c"):
        if name=="initial":
            archive = first_archive
            report = HERE/"ubuntu-games.json"
            machine = dict(order=["previous","trial"], run="51712665500")
        else:
            artifact = downloads/("contest-memory-"+name)
            pkg = json.loads((artifact/"trial/package.json").read_bytes())
            assert pkg == json.loads((HERE/"package.json").read_bytes())
            evidence = artifact/"evidence"
            archive, report = evidence/(name+".tar.gz"), evidence/"games.json"
            machine = json.loads((evidence/"machine.json").read_bytes())
            assert machine["mode"]==name
        assert machine["order"]==(["trial","previous"] if name in ("repeat-a","repeat-c") else ["previous","trial"])
        archive_hashes[name]=sha256(archive.read_bytes()).hexdigest()
        with TemporaryDirectory() as temp:
            root=Path(temp)
            with tarfile.open(archive) as data:
                data.extractall(root,filter="data")
            output=root/"rescored.json"
            RUN["games"].score(root,output,only="serif",fixtures=RUN["contest_check"].CASES,builds=builds,
                               headings=RUN["games"].read(RUN["OPTICS"]/"headings.json"))
            scores=json.loads(output.read_bytes())["serif"]
            for role in ROLES:
                check_original(scores[role],json.loads(report.read_bytes())["serif"][role])
            for role in ROLES:
                folder=root/"serif"/role
                for photo in (folder/"pictures").glob("*.jpg"):
                    assert sha256(photo.read_bytes()).hexdigest()==photo.stem
            pair={role:summarize(scores[role],root/"serif"/role) for role in ROLES}
            rows.append(dict(name=name,machine=machine,seed=scores["trial"]["seed"],opening=scores["trial"]["opening"],**pair))
    assert len({(r["seed"],r["opening"]) for r in rows})==1
    return dict(pairs=rows,archive_sha256=archive_hashes,
                rematches_pass=all(r["trial"]["complete_game"] for r in rows[1:]),
                complete_games={role:sum(r[role]["complete_game"] for r in rows) for role in ROLES},
                median_first_ms={role:round(median(r[role]["first_ms"] for r in rows),3) for role in ROLES},
                all_pictures={role:sum(r[role]["pictures"]==596 for r in rows) for role in ROLES},
                six_round_games={role:sum(r[role]["rounds"]==6 for r in rows) for role in ROLES},
                faster_pairs=sum(r["trial"]["first_ms"] < r["previous"]["first_ms"] for r in rows))


if __name__=="__main__":
    first, downloads, destination = (Path(arg).resolve() for arg in sys.argv[1:])
    destination.write_text(json.dumps(audit(first, downloads),indent=2)+"\n")
