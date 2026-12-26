"""Time both text readers on Linux and play the course with the previously late decision."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

from apply_reader import apply
from time_read import measure, HERE, BENCH


def native(root):
    root.mkdir()
    previous=root/"previous"
    prepare=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    pins=json.loads((HERE.parent/"package.json").read_bytes())
    prepare["stage"](previous,notebook_release={**pins,"release":"native-flight-restart"})
    kit=previous/"kit"
    source=previous/"source"
    helpers=next(c for c in json.loads((previous/"sdcp-contest.ipynb").read_bytes())["cells"] if c["id"]=="native-helpers")
    subprocess.run([sys.executable,"-c","".join(helpers["source"])],cwd=source,check=True)
    assert {p.name for p in source.glob("*.so")}==set(pins["native_helpers"])
    trial=root/"trial"
    shutil.copytree(source,trial)
    apply(trial/"agent.py")
    book=root/"shared-print.ipynb"
    subprocess.run([sys.executable,"build_submission.py",book],cwd=trial,check=True)
    archives=json.loads((HERE.parents[1]/"archives.json").read_bytes())
    for platform,asset in (("mac","flight-window-cameras.tar.gz"),("ubuntu","linux-flap-window.tar.gz")):
        raw=prepare["fetch"]("https://github.com/lucronn/sdcp/releases/download/"+archives["release"]+"/"+asset)
        assert sha256(raw).hexdigest()==archives["files"][asset]["sha256"]
        with tarfile.open(fileobj=BytesIO(raw)) as t:t.extractall(root/platform,filter="data")
    data=measure(source,trial,kit,root/"mac",root/"ubuntu")
    evidence=root/"reader-evidence"
    evidence.mkdir()
    (evidence/"ubuntu-timing.json").write_text(json.dumps(data,indent=2)+"\n")
    case=next(c for c in json.loads((HERE.parents[1]/"cases.json").read_bytes()) if c["name"]=="last-author")
    origin=root/"game-original"
    fixture=root/"game-kit"
    run_path(str(HERE.parents[3]/"prepare.py"))["prepare"]("dev",kit,origin,*case["viewport"])
    run_path(str(HERE.parents[3]/"repair_restart.py"))["repair"](origin,fixture)
    dest=root/"live"
    subprocess.run([sys.executable,BENCH/"unfamiliar-paddle/play.py",trial,fixture,book,dest,"course",
                    "--minutes",".5","--day",case["day"],"--seed-salt",case["salt"]],check=True)
    run_path(str(HERE.parents[2]/"pack_cameras.py"))["pack"](root,evidence/"shared-print-game.tar.gz",{"live"})
    actual=json.loads((dest/"practice.json").read_bytes())
    (evidence/"notebook.json").write_text(json.dumps({"notebook":sha256(book.read_bytes()).hexdigest(),
        "agent":sha256((trial/"agent.py").read_bytes()).hexdigest(),"steps":actual["steps"]},indent=2)+"\n")
    if actual["steps"]!=149 or any(actual[k] for k in ("agent_errors","dropped","refused")):
        raise ValueError("Incomplete live course. Camera retained.")


if __name__=="__main__":
    native(Path(sys.argv[1]).resolve())
