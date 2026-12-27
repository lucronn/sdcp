"""Rebuild the frozen racing notebook and repeat the camera checks on Linux."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from build import BASE, BENCH, HERE, build
from measure import compare
from practice import fresh, pack, play, starters


def save(path, data):
    path.write_text(json.dumps(data, indent=2)+"\n")


def run(root):
    preparer = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    selected = root/"input"
    pins = json.loads((BASE/"package.json").read_bytes())
    preparer["stage"](selected, notebook_release={**pins, "release":"faint-piece-colors"}, keep_source_archive=True)
    save(selected/"package.json", pins)
    source, kit, book = selected/"source", selected/"kit", selected/"sdcp-contest.ipynb"
    native, = [cell for cell in json.loads(book.read_bytes())["cells"] if cell["id"] == "native-helpers"]
    subprocess.run([sys.executable, "-c", "".join(native["source"])+"\nassert all(results.values())"], cwd=source, check=True)
    trial = root/"trial"
    actual = build(selected/"practice-source.tar.gz", kit, trial)
    assert actual == json.loads((HERE/"package.json").read_bytes())
    evidence = root/"evidence"
    evidence.mkdir()
    save(evidence/"package.json", actual)
    for release, filename in (("mixed-practice-roster","mac.tar.gz"), ("mixed-camera-replay","mac-context.tar.gz"),
                              ("mixed-camera-replay","ubuntu-race.tar.gz")):
        data = preparer["fetch"](f"https://github.com/lucronn/sdcp/releases/download/{release}/{filename}")
        (root/filename).write_bytes(data)
    old = BENCH/"mixed-practice-roster/complete-camera"
    camera = root/"camera-mac"
    restore = run_path(str(old/"archive.py"))
    restore["restore"](root/"mac.tar.gz", root/"mac-context.tar.gz", camera)
    archive = root/"ubuntu-race.tar.gz"
    assert sha256(archive.read_bytes()).hexdigest() == json.loads((old/"archives.json").read_bytes())[archive.name]["sha256"]
    linux = root/"camera-ubuntu"
    with tarfile.open(archive) as file:
        file.extractall(linux, filter="data")
    for name, recording in (("mixed",camera), ("ubuntu-race",linux)):
        save(evidence/("ubuntu-"+name+".json"), compare(source, trial/"installed", kit, recording))
    revised = trial/"sdcp-contest.ipynb"
    save(evidence/"ubuntu-public-starters.json", starters(camera, book, revised, kit, source, root/"starters"))
    play(root, book, revised, kit, source)
    save(evidence/"ubuntu-fresh.json", fresh(root))
    pack(root, evidence/"ubuntu-fresh-games.tar.gz")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
