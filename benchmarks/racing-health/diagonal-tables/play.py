"""Run the registered fresh servers with the selected practice reader and organizer kit."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import time_ns

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BASE = HERE.parent / "visible-bottom"
HOSTED = BENCH / "submission-output/public-roster/hosted-linux"
ORDERS = {
    "forward": ("selected", "trial", "trial", "selected"),
    "reverse": ("trial", "selected", "selected", "trial"),
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def prepare(root, prepared, candidate):
    selected, trial = root / "selected", root / "trial"
    stage = run_path(str(HOSTED / "prepare.py"))["stage"]
    stage(selected, notebook_release=read(BASE / "selection.json"), keep_source_archive=True)
    kit = selected / "kit"
    build = run_path(str(HERE / "build.py"))["build"]
    built = build(selected / "practice-source.tar.gz", kit, trial, prepared=prepared)
    if built != candidate:
        raise ValueError("Built trial differs from the registered package")
    return kit, selected / "source", selected / "sdcp-contest.ipynb", trial / "sdcp-contest.ipynb"


def record(dest, source, kit, book, role, tag, game, seconds, pins):
    timed = game == "off_line"
    archive = dest / (tag + ".tar.xz")
    assert digest(book) == pins["notebook"]
    pack = run_path(str(BENCH / "unfamiliar-paddle/pack.py"))["pack"]
    with TemporaryDirectory(dir=dest.parent) as temp:
        run = Path(temp) / "practice"
        command = [
            sys.executable, "-Bu", source / "practice_notebook.py", book, run,
            "--official", kit, "--games", game, "--minutes", str(seconds / 60),
            "--practice-date", "2026-12-23", "--practice-seed-salt", "selected-entry-dec23",
            "--hash-frames",
        ]
        if timed:
            command.append("--profile-decisions")
        started = time_ns()
        with (dest / (tag + ".log")).open("x") as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            for path in (run / "notebook/server.log", dest / (tag + ".log")):
                if path.exists():
                    print(path.read_text()[-1800:])
            if run.exists():
                run.rename(dest.parent / (tag + "-failed"))
            result.check_returncode()
        loaded = run / "notebook"
        ready = loaded / "listening.json"
        assert read(ready)["notebook_sha256"] == pins["notebook"]
        assert digest(loaded / "agent.py") == pins["agent"]
        helpers = sorted(p.name for p in loaded.glob("*.so"))
        assert helpers == pins["native_helpers"]
        extras = ["opening/00004.jpg"] if timed else []
        pack(run, archive, timings=timed, extra_files=extras)
        card = dict(
            role=role, game=game, seconds=seconds, notebook=pins["notebook"],
            session=read(ready)["profile_clock"]["session"], helpers=helpers,
            started_ns=started, agent_file_ns=(loaded / "agent.py").stat().st_mtime_ns,
            ready_ns=ready.stat().st_mtime_ns, sha256=digest(archive),
        )
        assert card["started_ns"] < card["agent_file_ns"] <= card["ready_ns"]
        save(dest / (tag + ".json"), card)
        print(tag, card["sha256"], flush=True)


def play(dest, group, kit, source, selected, trial, candidate):
    kit_pin = read(HOSTED / "inputs.json")
    for name, checksum in kit_pin["files"].items():
        if digest(kit / name) != checksum:
            raise ValueError("Organizer input mismatch in " + name)
    dest.mkdir(parents=True)
    save(dest / "environment.json", dict(
        reader=digest(source / "practice_notebook.py"), files=len(kit_pin["files"]),
        sdk=kit_pin["commit"], python=sys.version, platform=sys.platform,
    ))
    books = {"selected": selected, "trial": trial}
    packages = {"selected": read(BASE / "package.json"), "trial": candidate}
    if group in ORDERS:
        for i, role in enumerate(ORDERS[group], 1):
            record(dest, source, kit, books[role], role, f"{i}-{role}", "off_line", 6, packages[role])
    else:
        game, seconds = {"circuit": ("all", 30), "minute": ("cavebots", 60)}[group]
        record(dest, source, kit, trial, "trial", group, game, seconds, candidate)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("group", choices=(*ORDERS, "circuit", "minute"))
    cli.add_argument("--local", type=Path, nargs=4, metavar=("KIT", "SOURCE", "SELECTED", "TRIAL"))
    cli.add_argument("--prepared", action="store_true")
    args = cli.parse_args()
    variant = HERE / "prepared" if args.prepared else HERE
    candidate = read(variant / "package.json")
    root = args.root.resolve()
    paths = [p.resolve() for p in args.local] if args.local else prepare(root, args.prepared, candidate)
    play(root / "evidence", args.group, *paths, candidate)
