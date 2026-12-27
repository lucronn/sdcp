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


def native(root, *, purchase=False, nearby=False):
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
    trial = root / ("votes" if purchase or nearby else "trial")
    actual = build(parent / "practice-source.tar.gz", kit, trial)
    assert actual == json.loads((HERE / "package.json").read_bytes())
    study = HERE
    if purchase or nearby:
        study = HERE / "purchase"
        sys.path.insert(0, str(study))
        from build_purchase import purchase as build_purchase
        votes, trial = trial, root / ("purchase" if nearby else "trial")
        actual = build_purchase(votes / "practice-source.tar.gz", kit, trial)
        assert actual == json.loads((study / "package.json").read_bytes())

    if nearby:
        purchase_trial, trial = trial, root / "trial"
        study = HERE / "dig-rows" / "nearby"
        sys.path.insert(0, str(study))
        from build_near import build_near
        from march import DAY, SALT, march
        actual = build_near(purchase_trial / "practice-source.tar.gz", kit, trial)
        assert actual == json.loads((study / "package.json").read_bytes())

    maps = []
    archives = [("confirmation", "serial-cave-mining", "july-trial"), ("", "mine-scouting-evidence", "nov-trial")]
    if nearby:
        archives.append(("", "mine-scouting-evidence", "aug-trial"))
    for folder, tag, name in archives:
        pins = json.loads((HERE.parent/"scouting-order"/folder/"archives.json").read_bytes())[name]
        archive = earlier["fetch"](root, tag, pins["name"], pins["sha256"])
        assert archive.stat().st_size == pins["bytes"]
        target = root / name
        earlier["unpack"](archive, target)
        maps.append(target)

    with (root / "ubuntu-timing.json").open("w") as output:
        if nearby:
            run(study.parent / "measure.py", selected, purchase_trial / "installed", trial / "installed",
                kit, *maps[:2], "--nearby", "--august", maps[2], output=output)
        else:
            run(HERE / "benchmark.py", selected, trial / "installed", kit, *maps, output=output)
    minutes, day, salt = (".5", DAY, SALT) if nearby else (".75", "2032-01-14", "cave-vote-january14-v1")
    for role, pkg in (("parent", parent), ("trial", trial)):
        args = [BENCH/"unfamiliar-paddle/play.py", selected, kit, pkg/"sdcp-contest.ipynb",
                root/("live-"+role), "cavebots", "--published", "--minutes", minutes, "--day", day, "--seed-salt", salt]
        if role == "trial":
            args.extend(["--reuse-camera", root/"live-parent/pictures"])
        run(*args)
    result = march(root, kit) if nearby else compare(root, kit, study)
    (root/"ubuntu-live.json").write_text(json.dumps(result, indent=2)+"\n")
    pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/pack_cameras.py"))["pack"]
    name = "cave-purchase-originals.tar.gz" if purchase else "cave-votes-ubuntu.tar.gz"
    pack(root, root/("cave-dig-march-ubuntu.tar.gz" if nearby else name), ["live-parent", "live-trial"])
    if purchase:
        from receipts import pack as pack_ledgers
        pack_ledgers(root, root/"ubuntu-purchase-receipts.tar.gz")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--purchase", action="store_true")
    parser.add_argument("--nearby", action="store_true")
    args = parser.parse_args()
    native(args.root.resolve(), purchase=args.purchase, nearby=args.nearby)
