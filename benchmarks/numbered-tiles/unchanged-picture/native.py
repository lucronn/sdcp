"""Rebuild and time the notebooks on a native x86-64 host and run both fresh pairs."""
import json
from pathlib import Path
import platform
from runpy import run_path
import subprocess
import sys
import tarfile

from build import build, BENCH, HERE

def read(p):
    return json.loads(p.read_bytes())

def main(root):
    assert (platform.system(),platform.machine())==("Linux","x86_64")
    root.mkdir()
    api=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    base=read(HERE/"release.json")
    selected=root/"selected"
    api["stage"](selected,notebook_release=base,keep_source_archive=True)
    (selected/"installed").symlink_to("source",target_is_directory=True)
    cell,=[cell for cell in read(selected/"sdcp-contest.ipynb")["cells"] if cell["id"]=="native-helpers"]
    helpers=read(BENCH/"submission-output/runner-and-fifteen/package.json")["native_helpers"]
    compile_helpers="".join(cell["source"])+f"\nassert sorted(results)=={helpers!r} and all(results.values())"
    subprocess.run([sys.executable,"-c",compile_helpers],cwd=selected/"installed",check=True)
    kit=selected/"kit"
    trial=root/"candidate"
    assert build(selected/"practice-source.tar.gz",kit,trial)==read(HERE/"builds.json")["trial"]
    def extract(archives,tag,name,dest):
        pins=read(archives)
        data=api["verified"](api["fetch"](f"https://github.com/lucronn/sdcp/releases/download/{tag}/{name}"),
                             pins.get("files",pins)[name]["sha256"],name)
        packed=root/name
        packed.write_bytes(data)
        with tarfile.open(packed) as ar: ar.extractall(dest,filter="data")
    original=root/"original"
    extract(BENCH/"submission-output/runner-and-fifteen/archives.json",base["release"],"ubuntu-camera.tar.gz",original)
    upstream=root/"upstream"
    extract(HERE.parent/"arrow-direction/archives.json","numbered-tile-arrow-direction","fifteen-upstream.tar.gz",upstream)
    subprocess.run([sys.executable,HERE/"timing.py","measure","ubuntu",selected/"installed",trial/"installed",kit,original/"games/board",root/"ubuntu-timing.json"],check=True)
    subprocess.run([sys.executable,HERE/"games.py",root/"live",kit,selected,trial,upstream],check=True)

if __name__=="__main__": main(Path(sys.argv[1]).resolve())
