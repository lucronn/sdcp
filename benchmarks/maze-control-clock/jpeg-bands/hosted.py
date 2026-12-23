"""Restore the three original cameras and the pinned release on a native Linux host."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

from experiment import HERE, benchmark, build, cases, compare, original_camera

BENCH = HERE.parents[1]


def run(root):
    sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
    from prepare import stage
    sys.path.insert(0, str(BENCH / "flight-closing"))
    from verify import fetch
    root.mkdir(parents=True, exist_ok=True)
    cache = root / "downloads"
    cache.mkdir()
    release = root / "release"
    pins = json.loads((BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    stage(release, notebook_release=pins)
    source = release / "source"
    sys.path.insert(0, str(source))
    notebook = json.loads((release / "sdcp-contest.ipynb").read_bytes())
    native, = (c for c in notebook["cells"] if c["id"] == "native-helpers")
    subprocess.run([sys.executable, "-c", "".join(native["source"]) + "\nassert all(results.values())"],
                   cwd=source, check=True)
    binary = root / "bands.so"
    build(source, binary)
    output = root / "evidence"
    output.mkdir()
    def save(name, data):
        (output / name).write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    save("host.json", {"platform": platform.platform(), "machine": platform.machine(),
                       "libjpeg": subprocess.check_output(["pkg-config", "--modversion", "libjpeg"], text=True).strip(),
                       "release": sha256((release / "sdcp-contest.ipynb").read_bytes()).hexdigest(),
                       "decoder_source": sha256((source / "jpeg_rows.c").read_bytes()).hexdigest(),
                       "extension": sha256((HERE / "bands.c").read_bytes()).hexdigest()})
    save("boundary-cases.json", cases(binary))
    records = json.loads((HERE.parent / "scoreboard-columns/cameras.json").read_bytes())
    for name in ("february", "march", "august"):
        item = records[name]
        archive = fetch(cache, item["release"], item["filename"], item["sha256"])
        subprocess.run(["tar", "-xf", archive, "-C", root], check=True)
        game = root / item["directory"]
        save(name + "-checked.json", compare(binary, original_camera(game)))
    save("february-times.json", benchmark(source, binary, root / records["february"]["directory"]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    run(cli.parse_args().root.resolve())
