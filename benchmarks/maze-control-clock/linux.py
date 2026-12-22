"""Prepare both pinned downloads and run the registered ordering on this native machine."""
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from io import BytesIO

HERE=Path(__file__).resolve().parent
BENCH=HERE.parent
STAGER=BENCH/"submission-output/public-roster/hosted-linux"
sys.path.insert(0,str(STAGER))
from prepare import fetch, stage_kit, verified

ORDER=(("A-live","A",None),("A-playback","A","A-live"),("B-record","B",None),
       ("B-playback","B","B-record"),("B-live","B",None))


def measure(root):
    root.mkdir(parents=True,exist_ok=False)
    captures=root/"receipts"
    captures.mkdir()
    pins=json.loads((STAGER/"inputs.json").read_bytes())
    ids=json.loads((BENCH/"flight-closing/identity.json").read_bytes())
    kit=root/"kit"
    stage_kit(kit,pins)
    release="https://github.com/lucronn/sdcp/releases/download/"
    book=root/"sdcp-contest.ipynb"
    book.write_bytes(verified(fetch(release+"pictured-flight-briefs/"+book.name),ids["notebook"],"notebook"))
    source=root/"source"
    archive=verified(fetch(release+"flight-closing-receipts/practice-source.tar.gz"),ids["practice_source"],"practice source")
    with tarfile.open(fileobj=BytesIO(archive)) as tar:
        tar.extractall(source,filter="data")
    rebuilt=root/"rebuilt.ipynb"
    subprocess.run([sys.executable,"build_submission.py",rebuilt],cwd=source,check=True)
    assert rebuilt.read_bytes()==book.read_bytes()
    quota=Path("/sys/fs/cgroup/cpu.max")
    machine=dict(architecture=platform.machine(),os=platform.freedesktop_os_release()["PRETTY_NAME"],
                 cpu_model=next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                                 if line.startswith("model name")),None),
                 cpus=len(os.sched_getaffinity(0)),kernel=platform.release(),python=platform.python_version(),
                 playwright=version("playwright"),cpu_max=quota.read_text().strip() if quota.is_file() else None,
                 github_run=os.environ.get("GITHUB_RUN_ID"),notebook=ids["notebook"],practice_source=ids["practice_source"],
                 kit_commit=pins["commit"],verified_kit_files=len(pins["files"]))
    (captures/"machine.json").write_text(json.dumps(machine,indent=2)+"\n")
    for name,course,record in ORDER:
        folder=captures/name
        cmd=[sys.executable,HERE/"play.py",source,kit,book,folder,captures/"pictures","maze-clock-"+course.lower()]
        if record:
            cmd.extend(("--tape",captures/record/"turns.json"))
        with (captures/(name+".log")).open("w") as log:
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
        game, = json.loads((folder/"gga_run_details.json").read_bytes())["per_game_results"]
        print(name, game["render_stats"]["episode_wall_s"],game["cadence_stats"],flush=True)


def pack(root, game_names=None):
    sys.path.insert(0,str(BENCH/"animated-number-merge/linux-release"))
    from archive_replay import checksum, encode, verify_compressed

    receipts=root/"receipts"
    output=root/"published"
    output.mkdir(exist_ok=True)
    dest=output/(platform.machine()+".tar.zst")
    files={}
    for file in sorted(receipts.rglob("*")):
        relative=file.relative_to(receipts)
        if file.is_file() and not set(relative.parts).intersection(("notebook","shared")) and file.name!="diagnostic.ipynb":
            files[str(relative)]=(file.stat().st_size,checksum(file))
    images={}
    if game_names is None:
        game_names = [name for name, _, _ in ORDER]
    for name in game_names:
        trace=receipts/name/"turns.json"
        if trace.is_file():
            for row in json.loads(trace.read_bytes()):
                for _,key in row["recent"]:
                    images["pictures/"+key+".jpg"]=None
    names=[*sorted(set(files)-set(images)),*images]
    encode(receipts,files,names,dest)
    verify_compressed(dest,files)
    print(dest,dest.stat().st_size,checksum(dest),flush=True)


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    (pack if sys.argv[2:] == ["--pack"] else measure)(root)
