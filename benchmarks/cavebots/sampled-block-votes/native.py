"""Build both packages and run the registered comparison on a native Ubuntu worker."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from build import BENCH, HERE, PARENT, build
from live import compare


def run(*args, output=None, cwd=None):
    subprocess.run([sys.executable, *args], stdout=output, cwd=cwd, check=True)


def native(root):
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    earlier = run_path(str(BENCH / "maze-control-clock/verify.py"))
    parent = root / "base"
    kit = parent / "kit"
    release = {**json.loads((PARENT / "package.json").read_bytes()), "release": "confirmed-flight-retry"}
    prepare["stage"](parent, notebook_release=release, keep_source_archive=True)
    selected = parent / "source"
    book = json.loads((parent / "sdcp-contest.ipynb").read_bytes())
    helpers, = ["".join(c["source"]) for c in book["cells"] if c.get("id") == "native-helpers"]
    run("-c", helpers + "\nassert len(results) == 7 and all(results.values())", cwd=selected)
    trial = root / "trial"
    actual = build(parent / "practice-source.tar.gz", kit, trial)
    assert actual == json.loads((HERE / "package.json").read_bytes())

    maps = []
    for folder, tag, name in (("confirmation", "serial-cave-mining", "july-trial"),
                              ("", "mine-scouting-evidence", "nov-trial")):
        pins = json.loads((HERE.parent/"scouting-order"/folder/"archives.json").read_bytes())[name]
        archive = earlier["fetch"](root, tag, pins["name"], pins["sha256"])
        assert archive.stat().st_size == pins["bytes"]
        target = root / name
        earlier["unpack"](archive, target)
        maps.append(target)

    with (root / "ubuntu-timing.json").open("w") as output:
        run(HERE / "benchmark.py", selected, trial / "installed", kit, *maps, output=output)
    for role, pkg in (("parent", parent), ("trial", trial)):
        args = [BENCH/"unfamiliar-paddle/play.py", selected, kit, pkg/"sdcp-contest.ipynb",
                root/("live-"+role), "cavebots", "--published", "--minutes", ".75", "--day",
                "2032-01-14", "--seed-salt", "cave-vote-january14-v1"]
        if role == "trial":
            args.extend(["--reuse-camera", root/"live-parent/pictures"])
        run(*args)
    result = compare(root, kit)
    (root/"ubuntu-live.json").write_text(json.dumps(result, indent=2)+"\n")
    pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/pack_cameras.py"))["pack"]
    pack(root, root/"cave-votes-ubuntu.tar.gz", ["live-parent", "live-trial"])


if __name__ == "__main__":
    native(Path(sys.argv[1]).resolve())
