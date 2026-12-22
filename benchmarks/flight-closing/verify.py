"""Download the published files, rebuild the notebook and repeat the measurements."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
RELEASE = "https://github.com/lucronn/sdcp/releases/download/"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def fetch(root, tag, name, expected):
    file = root/name
    if not file.is_file() or digest(file) != expected:
        temp = root/(name+".part")
        with urlopen(Request(RELEASE+tag+"/"+name, headers={"User-Agent":"sdcp-progress"}),timeout=90) as response:
            with temp.open("wb") as out:
                shutil.copyfileobj(response,out)
        if digest(temp) != expected:
            raise ValueError(f"Unexpected checksum for {name}")
        temp.replace(file)
    return file


def verify(root):
    root.mkdir(parents=True,exist_ok=True)
    ids=json.loads((HERE/"identity.json").read_bytes())
    for study,tag in [(HERE.parent/"flight-crossing","flight-crossing-evidence"),(HERE,"flight-closing-receipts")]:
        evidence=json.loads((study/"evidence.json").read_bytes())
        file=fetch(root,tag,evidence["name"],evidence["sha256"])
        with tarfile.open(file) as tar:
            tar.extractall(root, filter="data")
    source=root/"practice-source"
    package=fetch(root,"flight-closing-receipts","practice-source.tar.gz",ids["practice_source"])
    with tarfile.open(package) as tar:
        tar.extractall(source,filter="data")
    book=root/"rebuilt.ipynb"
    subprocess.run([sys.executable,"build_submission.py",book],check=True,cwd=source)
    assert digest(book)==ids["notebook"]
    subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p","test_closing_flight_balance.py"],
                   cwd=source,check=True)
    subprocess.run([sys.executable,HERE/"audit.py",root/"crossing-flights",root/"closing-flights",source],check=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    verify(parser.parse_args().work.resolve())
