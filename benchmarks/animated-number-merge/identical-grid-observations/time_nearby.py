"""Download the two independently played pairs of games and time the nearby-grid probe."""

from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfileobj
from statistics import median
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def compare(root, case):
    root.mkdir()
    host, seed = case.split("-")
    name = f"{host}-seed-{seed}-previous.tar.gz"
    pins = read(HERE / "archives.json")[name]
    release = read(HERE / "release.json")["release"]
    archive = root / "camera.tar.gz"
    with (
        urlopen(
            f"https://github.com/lucronn/sdcp/releases/download/{release}/{name}",
            timeout=120,
        ) as source,
        archive.open("wb") as target,
    ):
        copyfileobj(source, target)
    assert (
        archive.stat().st_size == pins["bytes"]
        and sha256(archive.read_bytes()).hexdigest() == pins["sha256"]
    )
    cam = root / "camera"
    with tarfile.open(archive) as packed:
        packed.extractall(cam, filter="data")
    package = root / "selected"
    selected = BENCH / "worded-game-starts/direction-bindings/sentences"
    pin = read(selected / "release.json")
    run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))[
        "stage"
    ](package, notebook_release=pin)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](package)
    trial = HERE / "nearby_probe.py"
    pairs = []
    for i in range(6):
        pair = {}
        for mode in ("selected", "local") if i % 2 == 0 else ("local", "selected"):
            args = [sys.executable, trial, package, package / "kit", cam, mode]
            pair[mode] = json.loads(subprocess.check_output(args))
            assert pair[mode]["notebook"] == pin["notebook"]
        pairs.append(pair)
    counts = {
        mode: {
            key: median(row[mode][key] for row in pairs)
            for key in ("cpu_ms", "wall_ms")
        }
        for mode in ("selected", "local")
    }
    exact = all(
        row["local"]["response_digest"] == row["selected"]["response_digest"]
        for row in pairs
    )
    original = all(
        row[mode]["matches_live"] == row[mode]["turns"]
        for row in pairs
        for mode in ("selected", "local")
    )
    percent = 100 * (1 - counts["local"]["cpu_ms"] / counts["selected"]["cpu_ms"])
    data = dict(
        camera=name,
        camera_sha256=pins["sha256"],
        probe_sha256=sha256(trial.read_bytes()).hexdigest(),
        target_host="Ubuntu",
        original_responses=original,
        same_as_selected=exact,
        medians=counts,
        percent_less_cpu=percent,
        meets_five_percent=percent >= 5,
        samples=pairs,
    )
    out = root / "evidence" / case
    out.mkdir(parents=True)
    (out / "result.json").write_text(json.dumps(data, indent=2) + "\n")
    print(case, exact, original, percent)


if __name__ == "__main__":
    compare(Path(sys.argv[1]).resolve(), sys.argv[2])
