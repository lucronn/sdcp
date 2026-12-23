"""Restore the frozen contestant and unmodified July camera, then run the memory comparison."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
from check import compare


def measure(root):
    stock = root / "staged"
    pins = json.loads((BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    prepare = BENCH / "submission-output/public-roster/hosted-linux/prepare.py"
    runpy.run_path(str(prepare))["stage"](stock, notebook_release=pins)
    source = stock / "source"
    notebook = json.loads((stock / "sdcp-contest.ipynb").read_bytes())
    cell, = (c for c in notebook["cells"] if c["id"] == "native-helpers")
    subprocess.run([sys.executable, "-"], input="".join(cell["source"])+"\nassert all(results.values())",
                   text=True, cwd=source, check=True)
    release = HERE.parents[1] / "packed-onward/first-live-july-archive.json"
    (name, identity), = json.loads(release.read_bytes()).items()
    bundle = root / name
    url = "https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/" + name
    subprocess.run(["curl","--retry","3","-fsSL","-o",bundle,url], check=True)
    with bundle.open("rb") as file:
        assert file_digest(file,"sha256").hexdigest() == identity["sha256"] and bundle.stat().st_size == identity["bytes"]
    subprocess.run(["tar","--zstd","-xf",bundle,"-C",root], check=True)
    result = compare(source, stock / "kit", root / "full-packed-onward-july")
    folder = root / "memory"
    folder.mkdir()
    (folder / "linux.json").write_text(json.dumps(result,indent=2)+"\n")
    if not result["passed"]:
        raise SystemExit("The Linux comparison missed the registered limits")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    measure(parser.parse_args().root.resolve())
