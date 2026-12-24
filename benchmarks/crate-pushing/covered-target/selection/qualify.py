"""Run the isolated warehouse change through fresh boards or the regular stock circuit."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from games import BENCH, play, read
from fixture import stage
from package import build


def pairs(root, sdk, selected, candidate):
    layouts = {}
    index = 20
    for size, order in (([1050,880], ("trial","selected")), ([1190,920], ("selected","trial"))):
        while True:
            kit = root/f"covered-{index}"
            try:
                fixture = stage(sdk, kit, index, size)
            except ValueError as exc:
                if str(exc) != "No target is reachable without a push":
                    raise
                print("No walk to a target on layout",index,flush=True)
                index += 1
                continue
            break
        layouts[index] = fixture
        for role in order:
            book = selected if role == "selected" else candidate/"sdcp-contest.ipynb"
            play(root, kit, candidate/"installed", book, f"{index}-{role}", index)
        index += 1
    (root/"records/fixtures.json").write_text(json.dumps(layouts,indent=2)+"\n")


def stock(root, sdk, candidate, *, saves=False):
    book = candidate/"sdcp-contest.ipynb"
    pins = read(HERE/"builds.json")["trial"]
    with (root/"stock.log").open("x") as log:
        subprocess.run([sys.executable, "practice_notebook.py", book, root/"circuit", "--official", sdk,
                        "--games","all","--minutes",".5","--practice-date","2026-07-23","--reuse-tool-catalog",
                        "--hash-frames"],cwd=candidate/"installed",stdout=log,stderr=subprocess.STDOUT,check=True)
    retain = run_path(str(BENCH/"crate-pushing/goal-check/roster.py"))["retain_circuit"]
    retain(root/"circuit", root/"records/current", pins["notebook"])
    if saves:
        subprocess.run(["sudo","install","-d","-o",str(os.getuid()),"-g",str(os.getgid()),"/kaggle"],check=True)
        subprocess.run(["sudo","install","-m","0444",book,"/entry.ipynb"],check=True)
        subprocess.run([sys.executable,BENCH/"four-color-memory/sequences/save_layouts.py",sdk.parent,
                        root/"records/saves","--notebook-sha256",pins["notebook"],"--expected-helpers",
                        *read(candidate/"package.json")["native_helpers"]],check=True)


def run(root, suite, sdk, selected, candidate, *, hosted=False):
    root.mkdir(parents=True, exist_ok=True)
    pins = read(HERE/"builds.json")
    if hosted:
        install = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
        previous = root/"selected"
        install(previous, notebook_release=pins["parent"], keep_source_archive=True)
        sdk, selected, candidate = previous/"kit", previous/"sdcp-contest.ipynb", root/"candidate"
        build(previous/"practice-source.tar.gz", sdk, candidate, HERE)
    book = candidate/"sdcp-contest.ipynb"
    assert sha256(book.read_bytes()).hexdigest()==pins["trial"]["notebook"]
    assert sha256(selected.read_bytes()).hexdigest()==pins["selected"]["notebook"]
    a,b = read(selected),read(book)
    assert [c["id"] for c,d in zip(a["cells"],b["cells"],strict=True) if c!=d] == ["crate-puzzle"]
    assert all(a[k]==b[k] for k in a.keys()|b.keys() if k!="cells")
    if suite=="puzzles":
        pairs(root,sdk,selected,candidate)
    else:
        stock(root,sdk,candidate,saves=hosted)
    if hosted:
        out = root/"evidence"
        out.mkdir()
        archive = run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"]
        manifest = archive(root/"records",out/(suite+".tar.gz"))
        (out/"archive.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("suite",choices=("stock","puzzles"))
    p.add_argument("--hosted",action="store_true")
    for name in ("sdk","selected","candidate"):
        p.add_argument("--"+name,type=Path)
    a=p.parse_args()
    if not a.hosted and any(v is None for v in (a.sdk,a.selected,a.candidate)):
        p.error("Local qualification requires --sdk, --selected and --candidate")
    run(a.root.resolve(),a.suite,*(v.resolve() if v else None for v in (a.sdk,a.selected,a.candidate)),hosted=a.hosted)
