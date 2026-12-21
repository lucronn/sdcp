"""Run one registered stock animated 2048 game with the verified downloadable contestant."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import time
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent
IDS = json.loads((HERE / "sources.json").read_bytes())
FIXTURE = json.loads((PRIOR / "fixture.json").read_bytes())


def download(url, expected):
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={"User-Agent":"SDCP-practice-check"}), timeout=60) as response:
                data = response.read()
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected bytes from {url}")
    return data


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def prepare(root):
    kit = root / "kit"
    source = root / "source"
    kit.mkdir(parents=True)
    def fetch_sdk(item):
        name, expected = item
        path = kit / name
        path.parent.mkdir(exist_ok=True, parents=True)
        url = "https://raw.githubusercontent.com/YohanJaya/generalist-gaming-agent/"+IDS["sdk_commit"]+"/"+name
        path.write_bytes(download(url, expected))
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(fetch_sdk, IDS["sdk_files"].items()))
    sdk_hash=sha256(json.dumps(IDS["sdk_files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    assert sdk_hash==FIXTURE["sdk_files_sha256"]
    original=download("https://codeload.github.com/gabrielecirulli/2048/legacy.tar.gz/"+FIXTURE["revision"],IDS["game_archive"])
    with tarfile.open(fileobj=BytesIO(original)) as tar:
        entries={p.name.split("/",1)[1]:p for p in tar if p.isfile() and "/" in p.name}
        for name, expected in FIXTURE["game_files"].items():
            raw=tar.extractfile(entries[name]).read()
            assert sha256(raw).hexdigest()==expected
            out=kit/"assets/field"/name
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(raw)
    save(kit/"games.json",FIXTURE["registry"])
    release="https://github.com/lucronn/sdcp/releases/download/"+IDS["release"]+"/"
    book=root/"download.ipynb"
    book.write_bytes(download(release+"sdcp-contest.ipynb",IDS["notebook"]))
    raw=download(release+"practice-source.tar.gz",IDS["source"])
    with tarfile.open(fileobj=BytesIO(raw)) as tar:
        tar.extractall(source,filter="data")
    rebuilt=root/"rebuilt.ipynb"
    subprocess.run([sys.executable,source/"build_submission.py",rebuilt],cwd=source,check=True)
    assert rebuilt.read_bytes()==book.read_bytes()
    return kit,source,book


def archive(root):
    game=root/"game"
    path=root/"originals.tar.gz"
    public_files=("turns.jsonl","pictures.json","pictures","practice.json","gga_run_details.json",
                  "submission.parquet","last-hud.jpg","last-hud.json")
    with tarfile.open(path,"x:gz",compresslevel=2) as bundle:
        for name in ("identity.json","gateway.log","result.json","analysis"):
            item=root/name
            if item.exists():bundle.add(item,arcname=name)
        for name in public_files:
            if (game/name).exists():bundle.add(game/name,arcname="game/"+name)
    with path.open("rb") as stream:
        value=file_digest(stream,"sha256").hexdigest()
    (root/"originals.sha256").write_text(value+"  originals.tar.gz\n")


def run(root,case):
    root.mkdir(exist_ok=False,parents=True)
    kit,source,book=prepare(root)
    assert platform.system()=="Linux"
    config=IDS["cases"][case]
    save(root/"identity.json",dict(case=case,**config,notebook=IDS["notebook"],source=IDS["source"],
                                game=FIXTURE["revision"],runtime_files=len(IDS["sdk_files"]),game_files=len(FIXTURE["game_files"]),
                                system=platform.freedesktop_os_release()["PRETTY_NAME"],architecture=platform.machine()))
    script=PRIOR.parent/"unfamiliar-paddle/play.py"
    with (root/"gateway.log").open("x") as log:
        proc=subprocess.run([sys.executable,"-u",script,source,kit,book,root/"game","grid-a",
                             "--day",config["day"],"--seed-salt",config["salt"],"--minutes","12"],
                            stdout=log,stderr=subprocess.STDOUT)
    if proc.returncode:
        print((root/"gateway.log").read_text()[-4200:],flush=True)
        raise RuntimeError(f"Organizer exited {proc.returncode}")
    print("Organizer finished",case,flush=True)
    subprocess.run([sys.executable,HERE/"score_linux.py",root],check=True)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("case",choices=IDS["cases"])
    args=cli.parse_args()
    root=args.root.resolve()
    if root.exists():raise FileExistsError(root)
    try:
        run(root,args.case)
    finally:
        if (root/"identity.json").exists():
            archive(root)
