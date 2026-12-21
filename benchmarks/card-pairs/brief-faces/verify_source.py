"""Rebuild the parent and trial notebooks and verify the recorded selection."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from verify import base_for, reassemble


def read(path):
    return json.loads(path.read_bytes())


def check_witnesses(study, repo, source, work):
    sys.path.insert(0,str(source))
    from agent import game_thumbnail
    from card_pairs import difference, face_difference, sample
    for name in ("trial-known","trial-fresh"):
        full = work/(name+".tar")
        records, packets = reassemble(study/name,base_for(name,study,repo),full)
        rows = [json.loads(row) for row in records["turns.jsonl"].splitlines()]
        trace = read(study/name/"witnesses.json")
        assert trace["controls_replayed"] == len(rows)
        if name == "trial-known":
            assert trace["events"], "Missing evidence from the diagnostic game"
        with tarfile.open(full) as archive:
            for event in trace["events"]:
                packet, = [p for p in packets if p["frame"]==event["frame"]]
                recent = [[event["earlier_s"],event["earlier_jpeg"]],[event["game_s"],event["current_jpeg"]]]
                assert packet["recent"][-2:] == recent and packet["image"]==event["current_jpeg"]
                assert any(r["seconds"]==event["selected_s"] and r["tool"]=="click" for r in rows)
                assert event["selected_s"]<event["earlier_s"] and 0.025<=event["game_s"]-event["earlier_s"]<=0.075
                faces = []
                for _,key in recent:
                    pixels=game_thumbnail(archive.extractfile("pictures/"+key+".jpg").read(),480)
                    faces.append([sample(pixels,event[k]) for k in ("first_box","second_box")])
                assert face_difference(*faces[1])<17
                assert all(difference(a,b)<7 for a,b in zip(*faces,strict=True))


def verify(study, repo):
    identity = read(study/"identity.json")
    assert sha256((study/"practice-source.tar.gz").read_bytes()).hexdigest() == identity["source"]
    parent = repo/"benchmarks/maze-last-return"
    assert read(parent/"selection.json")["after"] == identity["parent"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for role, folder in (("parent",parent),("candidate",study)):
            src = root/role
            src.mkdir()
            with tarfile.open(folder/"practice-source.tar.gz") as archive:
                archive.extractall(src, filter="data")
            dest = root/(role+".ipynb")
            subprocess.run([sys.executable, "build_submission.py", str(dest)],cwd=src,check=True)
            assert sha256(dest.read_bytes()).hexdigest() == identity[role]
            if role == "candidate":
                assert sha256((src/"agent.py").read_bytes()).hexdigest() == identity["agent"]
                subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p","test_card_witness.py"],
                               cwd=src,check=True)
                check_witnesses(study,repo,src,root)
            agent_hash = sha256((src/"agent.py").read_bytes()).hexdigest()
            side = "parent" if role=="parent" else "trial"
            for board in ("known","fresh"):
                assert read(study/(side+"-"+board)/"gateway.json")["agent"] == agent_hash
    result = read(study/"results.json")
    decision = read(study/"selection.json")
    assert (decision["parent"],decision["candidate"],decision["passed"]) == (identity["parent"],identity["candidate"],result["qualified"])
    assert (decision["selected"] and result["qualified"] and decision["after"]==identity["candidate"]
            or not decision["selected"] and decision["before"]==decision["after"])
    for log in ["suite.txt","rebuilt-suite.txt"] + (["installed-suite.txt"] if decision["selected"] else []):
        text = (study/log).read_text()
        assert "Ran 491 tests" in text and text.endswith("OK\n")
    print("Rebuilt the two notebooks and checked the recorded selection.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
