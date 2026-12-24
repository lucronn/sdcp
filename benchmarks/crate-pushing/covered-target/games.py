"""Play both saved notebooks and independently reproduce the staged starting position."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from fixture import BENCH, HERE, stage


def read(path):
    return json.loads(path.read_bytes())


def walk_book(template, keys, path):
    # This evaluator-only participant reproduces the initial position in the unmodified game.
    notebook = read(template)
    agent, = [cell for cell in notebook["cells"] if cell["id"] == "agent"]
    agent["source"] = ("%%writefile agent.py\nfrom gga.protocol import Action\n\n"
                       "class Agent:\n    def __init__(self):\n"
                       f"        self.keys = iter({keys!r})\n\n"
                       "    def step(self, obs, tools):\n        key = next(self.keys, None)\n"
                       "        return Action('press_key', {'key':key}) if key else Action('skip', {})\n").splitlines(True)
    path.write_text(json.dumps(notebook) + "\n")


def play(root, kit, source, book, name, index, seconds=30):
    records = root / "records"
    records.mkdir(exist_ok=True)
    output = records / name
    command = [sys.executable, BENCH / "unfamiliar-paddle/play.py", source, kit, book, output,
               "warehouse", "--minutes", str(seconds/60), "--day", "2028-07-20",
               "--seed-salt", "covered-square-"+str(index), "--profile-decisions"]
    with (root / (name+".log")).open("x") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(name, "finished", flush=True)


def games(root, sdk, parent, selected_book, trial, *, reuse_development=False):
    root.mkdir(exist_ok=True, parents=True)
    pins = read(HERE / "builds.json")
    books = {"trial": trial/"sdcp-contest.ipynb", "selected": selected_book, "parent": parent/"sdcp-contest.ipynb"}
    for role, path in books.items():
        assert sha256(path.read_bytes()).hexdigest() == pins[role]["notebook"]
    source = trial / "installed"
    dev = root / "covered-13"
    if reuse_development:
        assert (root/"records/13-parent/practice.json").is_file()
        assert read(dev/"practice-fixture.json")["index"] == 13
    else:
        stage(sdk, dev, 13, [1050,880])
        play(root, dev, source, books["parent"], "13-parent", 13)
    play(root, dev, source, books["trial"], "13-trial", 13)
    original = root/"original-13"
    normal = stage(sdk, original, 13, [1050,880], mode="original")
    scripted = root/"ordinary-walk.ipynb"
    walk_book(books["parent"], normal["keys"], scripted)
    play(root, original, source, scripted, "13-walk", 13, max(4, len(normal["keys"])+2))
    missing = root/"missing-13"
    stage(sdk, missing, 13, [1050,880], mode="missing")
    play(root, missing, source, books["trial"], "13-missing", 13, 8)
    results = {}
    for size, roles in [([1050,880], ("selected","trial")), ([1190,920], ("trial","selected"))]:
        index = max(results, default=14) + 1
        while True:
            kit = root/f"covered-{index}"
            try:
                fixture = stage(sdk, kit, index, size)
            except ValueError as exc:
                if str(exc) != "No target is reachable without a push":
                    raise
                print("No reachable target on layout", index, flush=True)
                index += 1
                continue
            break
        results[index] = fixture
        for role in roles:
            play(root, kit, source, books[role], f"{index}-{role}", index)
    (root/"records/fixtures.json").write_text(json.dumps(
        {str(i):f for i,f in [(13,read(dev/"practice-fixture.json")),*results.items()]}, indent=2)+"\n")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("root","sdk","parent","selected_book","trial"):
        p.add_argument(name, type=Path)
    p.add_argument("--reuse-development", action="store_true")
    a = p.parse_args()
    games(*(x.resolve() for x in (a.root,a.sdk,a.parent,a.selected_book,a.trial)),reuse_development=a.reuse_development)
