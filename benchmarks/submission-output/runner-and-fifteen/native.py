"""Rebuild from both public parents and play a complete mixed circuit on native Linux."""
from io import BytesIO
import json
from pathlib import Path
import platform
from runpy import run_path
import subprocess
import sys
import tarfile

from build import BENCH, HERE, PUZZLE, RUNNER, build
from mixed import prepare


def read(p):
    return json.loads(p.read_bytes())


def main(root):
    assert (platform.system(),platform.machine())==("Linux","x86_64")
    root.mkdir()
    host=BENCH/"submission-output/public-roster/hosted-linux"
    prep=run_path(str(host/"prepare.py"))
    fetch,verified=prep["fetch"],prep["verified"]
    kit=root/"ordinary-kit"
    prep["stage_kit"](kit,read(host/"inputs.json"))
    parts=[]
    for label,study in (("runner",RUNNER),("puzzle",PUZZLE)):
        receipt=read(study/"archives.json")
        name="practice-source.tar.gz"
        url=f"https://github.com/lucronn/sdcp/releases/download/{receipt['release']}/{name}"
        part=root/(label+".tar.gz"); part.write_bytes(verified(fetch(url),read(study/"package.json")["source"],label))
        parts.append(part)
    built=build(root/"candidate",*parts,kit)
    assert built==read(HERE/"builds.json")
    game=read(RUNNER.parent/"protocol.json")
    upstream=root/"runner-upstream"
    for name,expected in game["files"].items():
        path=upstream/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(verified(fetch("https://raw.githubusercontent.com/wayou/t-rex-runner/"+game["revision"]+"/"+name),expected,name))
    runner=root/"runner-kit"
    run_path(str(RUNNER.parent/"prepare.py"))["prepare"](upstream,kit,runner)
    puzzle_bench=BENCH/"numbered-tiles/arrow-direction"
    name="fifteen-upstream.tar.gz"
    link="https://github.com/lucronn/sdcp/releases/download/numbered-tile-arrow-direction/"+name
    data=verified(fetch(link),read(puzzle_bench/"archives.json")[name]["sha256"],name)
    with tarfile.open(fileobj=BytesIO(data)) as ar:
        ar.extractall(root/"tile-upstream",filter="data")
    puzzle=run_path(str(puzzle_bench/"play.py"))["prepare"](root/"tile",root/"tile-upstream",kit,4,"tile",seed=462817,height=4)
    mixed=root/"mixed-kit"
    prepare(runner,puzzle,mixed)
    installed=root/"candidate/installed"
    book=root/"candidate/sdcp-contest.ipynb"
    subprocess.run([sys.executable,HERE/"mixed.py","play",installed,mixed,book,root/"games","--reverse"],check=True)
    subprocess.run([sys.executable,HERE/"recording.py",root/"games",root/"ubuntu-camera.tar.gz"],check=True)
    with (root/"result.json").open("x") as f:
        subprocess.run([sys.executable,HERE/"audit.py",root/"games",installed,mixed,HERE/"reference-ubuntu",built["package"]["notebook"],"--reverse"],stdout=f,check=True)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
