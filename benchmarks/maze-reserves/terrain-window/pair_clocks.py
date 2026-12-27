"""Time the selected notebook and the strip reader on identical original JPEGs."""
from argparse import ArgumentParser
from contextlib import contextmanager
import json
from pathlib import Path
import platform
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from build_trial import HERE, PARENT, BENCH, build_trial, digest, read

REPLAYER = PARENT.parent / "visible-charge/last-point/reduced-camera/replay.py"
KIT_PINS = BENCH / "submission-output/public-roster/hosted-linux/inputs.json"
ROLES = ("selected", "trial")
PAIRS = 4


def install(root):
    native = run_path(str(BENCH / "maze-flower-approach/shared-arrow/pictured-landings/qualification/native.py"))
    subprocess.run([sys.executable, "-B", native["__file__"], "stage", root, "dec11", "trial",
                    "--study", PARENT / "series.json"], check=True)
    base = root / "packages/trial"
    native["check_suite"](root, base)
    kit = base / "kit"
    trial = root / "candidate"
    result = build_trial(base / "practice-source.tar.gz", kit, trial)
    assert result == read(HERE / "package.json")
    return kit, base / "source", base / "sdcp-contest.ipynb", trial


def verify(kit, selected, book, trial):
    files = read(KIT_PINS)["files"]
    assert len(files) == 102
    for name, expected in files.items():
        assert digest(kit / name) == expected, name
    inputs = dict(selected=(selected, book), trial=(trial / "installed", trial / "sdcp-contest.ipynb"))
    assert read(trial / "package.json") == read(HERE / "package.json")
    for role, folder in zip(ROLES, (PARENT, HERE), strict=True):
        source, notebook = inputs[role]
        pin = read(folder / "package.json")
        assert digest(notebook) == pin["notebook"] and digest(source / "agent.py") == pin["agent"]
        assert sorted(p.name for p in source.glob("*.so")) == pin["native_helpers"]
    return inputs


@contextmanager
def recording(case):
    sys.path.insert(0, str(PARENT))
    from check_steps import restore_member
    from fresh import load_case
    index = read(PARENT / "series-archives.json")
    plan = read(PARENT / "series.json")
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        rows, _, game, _, name = load_case(case, "trial", plan, index, folder, study=PARENT)
        assert game == read(PARENT / "results.json")["boards"][case]["trial"]
        archive = folder / index["pairs"]["ubuntu-" + case + "-trial"]["practice-records.tar.gz"]
        with tarfile.open(archive) as contents:
            for filename in ("turns.jsonl.gz", "practice.json"):
                (folder / filename).write_bytes(contents.extractfile("trial/" + filename).read())
        assert len(rows) == 1199 and read(folder / "practice.json")["game_s"] == 240
        camera = restore_member(name, index, folder)
        (folder / "decisions.zst").symlink_to(camera)
        yield folder


def run_case(root, case, kit, inputs):
    evidence = root / "evidence" / case
    evidence.mkdir(parents=True)
    with recording(case) as camera:
        orders = []
        for pair in range(PAIRS):
            order = ROLES if pair % 2 == 0 else ROLES[::-1]
            for role in order:
                source, notebook = inputs[role]
                destination = evidence / str(pair + 1) / role
                subprocess.run([sys.executable, "-B", REPLAYER, source, kit, camera, notebook, destination],
                               check=True)
            orders.append(order)
        for role, (source, notebook) in inputs.items():
            subprocess.run([sys.executable, "-B", HERE / "trace_window.py", source, kit, camera, notebook,
                            evidence / "trace" / role], check=True)
        receipt = dict(host=platform.system(), machine=platform.machine(), python=platform.python_version(),
                       camera=digest(camera / "decisions.zst"), orders=orders)
        (evidence / "clock.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--local", nargs=4, type=Path, metavar=("KIT", "SOURCE", "BOOK", "TRIAL"))
    parser.add_argument("--case", choices=read(PARENT / "series.json")["days"])
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions are required for the replay checks")
    root = args.root.resolve()
    paths = [p.resolve() for p in args.local] if args.local else install(root)
    inputs = verify(*paths)
    for label in [args.case] if args.case else read(PARENT / "series.json")["days"]:
        run_case(root, label, paths[0], inputs)
