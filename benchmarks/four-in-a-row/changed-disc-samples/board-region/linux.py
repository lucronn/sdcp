"""Repeat the registered CPU and exact-pixel comparisons on Linux public downloads."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path[:0] = [str(BENCH/"submission-output/public-roster/hosted-linux"),str(HERE.parents[1])]
from prepare import stage
from build import install_helpers

CAMERA = "ecdcc5afe49e55b9cb1dc750c3f80f0d3148e895a81d9a4c1865af8726bace62"


def repeat(out):
    out.mkdir()
    pins = json.loads((HERE/"releases.json").read_bytes())
    measurements = HERE.parent/"measure.py"
    with TemporaryDirectory() as work:
        root = Path(work)
        for role, pin in pins.items():
            stage(root/role, notebook_release=pin)
            install_helpers(root/role)
        subprocess.run(["gh","release","download","pictured-winning-disc","--repo","lucronn/sdcp",
                        "--pattern","earlier-original-games.tar.zst","--dir",root],check=True)
        archived = root/"earlier-original-games.tar.zst"
        assert sha256(archived.read_bytes()).hexdigest() == CAMERA
        raw = root/"originals.tar"
        subprocess.run(["zstd","-qd",archived,"-o",raw],check=True)
        with tarfile.open(raw) as data:
            data.extractall(root/"originals",filter="data")
        kit = root/"release/kit"
        def record(name, *args):
            with (out/name).open("x") as dest:
                subprocess.run([sys.executable,measurements,*args,"--study",HERE],stdout=dest,check=True)
        record("ubuntu-timing.json","panel",root/"release/source",root/"trial/source",kit,root/"originals")
        for name in ("development","transfer"):
            game = root/"originals"/(name+"-trial")
            record(name+"-cells.json","audit",root/"trial/source",kit,game)
            for role in pins:
                record(name+"-"+role+"-profile.json","one",role,root/role/"source",kit,game,"--profile")


if __name__ == "__main__":
    repeat(Path(sys.argv[1]).resolve())
