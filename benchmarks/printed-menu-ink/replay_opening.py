"""Isolate the instruction and optical changes on identical, verified first requests."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from build import BENCH, HERE, PARENT, read


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay(archives, source, kit, old_book, new_book, parent_source, out):
    pins=read(HERE/"candidate.json"),read(PARENT/"candidate.json")
    assert digest(new_book)==pins[0]["notebook"] and digest(old_book)==pins[1]["notebook"]
    assert digest(parent_source)==read(BENCH/"maze-control-clock/printed-reader-circuits/package.json")["source"]
    out.mkdir()
    sys.path[:0]=[str(kit),str(source),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns, participant
    from kaggle_evaluation.gga_gateway import _parse_action
    with TemporaryDirectory() as tmp:
        clean=Path(tmp)
        with tarfile.open(parent_source) as parent:
            parent.extractall(clean,filter="data")
        # Keep only the new public-brief parser. Every OCR module comes from the parent.
        shutil.copyfile(source/"agent.py",clean/"agent.py")
        assert digest(clean/"agent.py")==pins[0]["agent"]
        grammar=out/"quoted-brief-only.ipynb"
        subprocess.run([sys.executable,clean/"build_submission.py",grammar],cwd=clean,check=True)
    report={}
    for version,book in (("parent",old_book),("quoted_brief_only",grammar),("candidate",new_book)):
        row={"notebook":digest(book),"cases":{}}
        for case in ("unique","duplicate"):
            folder=archives/case/"trial"
            with participant(source,kit,book,out/(version+"-"+case)) as (client,identity):
                assert identity==row["notebook"]
                it=camera_turns(folder,len(read(folder/"pictures.json")),client.serialize_request)
                try:
                    turn,ctx,obs,tools,request=next(it)
                finally:
                    it.close()
                response=client.send("predict",request)
                if response.get("meta",{}).get("error"):
                    raise RuntimeError("Participant failed on the recorded request")
                tool,params=_parse_action(response)
            row["cases"][case]=dict(wire=ctx["wire_sha256"],image=turn["image_sha256"],tool=tool,params=params)
            if version in ("candidate","parent"):
                live=archives/case/("trial" if version=="candidate" else "previous")/"turns.jsonl"
                first=json.loads(live.read_bytes().splitlines()[0])
                assert first["image_sha256"]==turn["image_sha256"]
                row["cases"][case]["matched_live"]=(tool,params)==(first["tool"],first["params"])
        report[version]=row
    for case in ("unique","duplicate"):
        assert len({r["cases"][case]["wire"] for r in report.values()})==1
    (out/"ablation.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    replay(*(Path(v).resolve() for v in sys.argv[1:]))
