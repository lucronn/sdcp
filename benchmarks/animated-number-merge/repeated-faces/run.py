"""Restore the pinned releases and cameras for one independent Ubuntu job."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from urllib.request import urlopen

from measure import BENCH, HERE, panel, read


def extract(camera, archive, out):
    pin = read(HERE/"cameras.json")[camera]
    if sha256(archive.read_bytes()).hexdigest() != pin["sha256"] or archive.stat().st_size != pin["bytes"]:
        raise ValueError(f"Archive differs for {camera}")
    out.mkdir(parents=True)
    with tarfile.open(archive) as packed:
        packed.extractall(out,filter="data")
    return out


def hosted(root, case):
    root.mkdir()
    pins = {"previous":read(BENCH/"worded-game-starts/direction-bindings/sentences/release.json"),
            "trial":read(HERE/"release.json")}
    is_live = case.startswith("seed-")
    roles = (case.split("-")[-1],) if is_live else tuple(pins)
    prepare = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    helpers = run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"]
    for role in roles:
        package = root/role
        prepare(package,notebook_release=pins[role])
        helpers(package)
    if is_live:
        from live import play
        play(root, role, case.split("-")[1], package, package/"kit", None)
    else:
        pin = read(HERE/"cameras.json")[case]
        archive = root/"camera.tar.gz"
        with urlopen(pin["url"],timeout=120) as response:
            archive.write_bytes(response.read())
        camera = extract(case,archive,root/"camera")
        panel(root/"previous",root/"trial",root/"trial/kit",camera,root/"evidence"/case)


if __name__=="__main__":
    hosted(Path(sys.argv[1]).resolve(),sys.argv[2])
