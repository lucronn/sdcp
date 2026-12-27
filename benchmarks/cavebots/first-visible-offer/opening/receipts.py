"""Pack or restore just the original score witnesses and control ledgers for these four organizer games."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

RECORDS = {"turns.jsonl", "practice.json", "submission.parquet"}
PHOTOS = ("cave-dig-", "cave-battle-", "cave_build_offer-", "cave_build_spend-")


def members(folder):
    files = [p for p in folder.iterdir() if p.is_file() and (p.name in RECORDS or p.name.startswith(PHOTOS))]
    if {p.name for p in files}.intersection(RECORDS) != RECORDS:
        raise ValueError(f"Incomplete game in {folder}")
    return sorted(files)


def pack(games, arm, destination):
    names = ("opening", "later", "june/selected", "june/"+arm)
    with destination.open("xb") as output, subprocess.Popen(
        ["zstd","-q","-9","--long=25","-c"], stdin=subprocess.PIPE, stdout=output,
    ) as proc:
        with tarfile.open(fileobj=proc.stdin, mode="w|") as tar:
            for name in names:
                for path in members(games/name):
                    entry = tarfile.TarInfo(name+"/"+path.name)
                    entry.size = path.stat().st_size
                    with path.open("rb") as file:
                        tar.addfile(entry,file)
        proc.stdin.close()
        if proc.wait():
            raise ValueError("Could not pack game receipts")
    with TemporaryDirectory() as tmp:
        restore(destination,Path(tmp))
        for name in names:
            for original in members(games/name):
                assert (Path(tmp)/name/original.name).read_bytes()==original.read_bytes()


def restore(source, output):
    with subprocess.Popen(["zstd","-dc",source],stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout,mode="r|") as tar:
            for entry in tar:
                if not entry.isfile():
                    raise ValueError("Expected only ordinary files")
                tar.extract(entry,output,filter="data")
        if proc.wait():
            raise ValueError("Could not restore receipts")


if __name__ == "__main__":
    if sys.argv[1]=="pack":
        games,arm,output=sys.argv[2:]
        path=Path(output)
        pack(Path(games),arm,path)
        print(json.dumps(dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())))
    elif sys.argv[1]=="restore":
        restore(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        raise SystemExit("Expected pack or restore")
