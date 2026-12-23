"""Package the trial over the exact released source inventory and test a clean installation."""
from argparse import ArgumentParser
import gzip
from hashlib import file_digest
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def package(parent, source, kit, dest, study=HERE):
    config = json.loads((study / "practice.json").read_bytes())
    pins = json.loads((study / "builds.json").read_bytes())
    if digest(parent) != config["source"]:
        raise ValueError("Parent source archive differs from the selected release")
    dest.mkdir(exist_ok=True, parents=True)
    archive = dest / "practice-source.tar.gz"
    changed = []
    with tarfile.open(parent) as old, archive.open("wb") as out:
        with gzip.GzipFile(fileobj=out, mode="wb", filename="", mtime=0) as gz, tarfile.open(fileobj=gz, mode="w|") as new:
            for item in sorted((i for i in old if i.isfile()), key=lambda i: i.name):
                data = (source / item.name).read_bytes()
                if data != old.extractfile(item).read():
                    changed.append(item.name)
                fresh = tarfile.TarInfo(item.name)
                fresh.mode, fresh.size = item.mode, len(data)
                new.addfile(fresh, BytesIO(data))
    if changed != ["corridor.py","tests/test_corridor.py"]:
        raise ValueError(f"Unexpected source differences: {changed}")
    installed = dest / "installed"
    with tarfile.open(archive) as original:
        original.extractall(installed,filter="data")
    book = dest / "sdcp-contest.ipynb"
    subprocess.run([sys.executable,"build_submission.py",book],cwd=installed,check=True)
    if digest(book) != pins["trial"]["notebook"]:
        raise ValueError("The packaged source did not rebuild the frozen notebook")
    native, = (c for c in json.loads(book.read_bytes())["cells"] if c["id"]=="native-helpers")
    subprocess.run([sys.executable,"-"],input="".join(native["source"])+"\nassert all(results.values())",text=True,
                   cwd=installed,check=True)
    testlog = dest / "installed-tests.log"
    with testlog.open("w") as output:
        subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=installed,check=True,
                       env={**os.environ,"PYTHONPATH":str(kit)},stdout=output,stderr=output)
    expected = config["test_counts"][1]
    log = testlog.read_text()
    if f"Ran {expected} tests in " not in log or "skipped" in log or not log.rstrip().endswith("OK"):
        raise ValueError("Installed test suite was incomplete")
    return {"parent_source":digest(parent),"source":digest(archive),"notebook":digest(book),"files":changed,
            "source_bytes":archive.stat().st_size,"installed_tests":expected}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("parent","source","kit","dest"):
        cli.add_argument(name,type=lambda value:Path(value).resolve())
    cli.add_argument("--study", type=lambda p:Path(p).resolve(), default=HERE)
    a=cli.parse_args()
    result=package(a.parent,a.source,a.kit,a.dest,a.study)
    (a.dest/"package.json").write_text(json.dumps(result,indent=2)+"\n")
