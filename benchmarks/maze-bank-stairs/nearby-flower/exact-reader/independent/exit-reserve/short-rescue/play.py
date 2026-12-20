"""Play one first-attempt notebook game and retain the original junction pictures."""
from argparse import Namespace
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

DAYS = {"november": "2026-11-11", "july": "2026-07-23", "june": "2026-06-15"}
WINDOWS = {"november": [(1520,1564),(1812,1860)], "july": [(7068,7264)], "june": [(3860,3928)]}


def play(label, project, official, book, work, reference):
    sys.path.insert(0,str(project))
    import practice_notebook as practice
    identity = json.loads((Path(__file__).parent / "identity.json").read_bytes())["candidate"]
    assert sha256(book.read_bytes()).hexdigest() == identity
    with reference.open() as file:
        baseline = {r["frame"]:r for r in map(json.loads,file)}
    out = work / label
    job = work / (label+".job.json")
    if out.exists() or job.exists():
        raise FileExistsError(out)

    class Pictures(practice.Observations):
        fork = None
        def record(self, log, packet, reply, elapsed_ms):
            super().record(log,packet,reply,elapsed_ms)
            frame, image = packet["frame"], packet["image"]
            old = baseline.get(frame)
            different = (self.fork is None and old is not None and
                         (reply.get("tool"),reply.get("params") or {}) != (old["tool"],old["params"]))
            retained_window = any(first <= frame <= last for first,last in WINDOWS[label])
            near_fork = self.fork is not None and self.fork <= frame <= self.fork+24
            if not (different or retained_window or near_fork):
                return
            digest = sha256(image).hexdigest()
            if different and old["image_sha256"] == digest:
                self.fork = frame
            if retained_window or near_fork or self.fork == frame:
                pictures = self.folder / "junction"
                pictures.mkdir(exist_ok=True)
                filename = pictures / (digest+".jpg")
                if not filename.exists():
                    filename.write_bytes(image)
                with (self.folder / "junction.jsonl").open("a") as retained:
                    retained.write(json.dumps(dict(frame=frame,sha256=digest))+"\n")

    practice.Observations = Pictures
    receipt = dict(host="mac",label=label,date=DAYS[label],notebook=identity,start_ns=time.monotonic_ns())
    job.write_text(json.dumps(receipt,indent=2)+"\n")
    try:
        args=Namespace(notebook=book,output=out,games="blarglike",minutes=10,
                       practice_date=practice.practice_day(DAYS[label]),reuse_tool_catalog=True,
                       maze_motion=True,hash_frames=True,profile_decisions=False,cave_digs=False)
        with practice.official_dataset(official) as dataset:
            practice.practice(args,dataset)
    except BaseException:
        receipt["exit"]=1
        raise
    else:
        receipt["exit"]=0
    finally:
        receipt["end_ns"]=time.monotonic_ns()
        job.write_text(json.dumps(receipt,indent=2)+"\n")


if __name__=="__main__":
    play(sys.argv[1],*(Path(a).resolve() for a in sys.argv[2:]))
