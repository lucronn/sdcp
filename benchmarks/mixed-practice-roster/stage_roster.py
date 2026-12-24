"""Combine original public entries and four pinned external episodes under the stock SDK."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import shutil
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
HOST = BENCH / "submission-output/public-roster/hosted-linux"
MEMORY = BENCH / "four-color-memory/flash-format/independent-modes"
CRATES = BENCH / "crate-pushing/goal-check"
COLUMNS = BENCH / "four-in-a-row"
ANONYMOUS = {"columns", "warehouse", "memory_easy", "memory_hard"}


def read(path):
    return json.loads(path.read_bytes())


def stage(sdk, root, cache=None):
    kit = root / "kit"
    pins = read(HOST/"inputs.json")
    for name, digest in pins["files"].items():
        assert sha256((sdk/name).read_bytes()).hexdigest() == digest, name
    shutil.copytree(sdk, kit, ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    registry = read(kit/"games.json")
    games = registry["games"]
    assert len(games)==4 and all(row["published"] for row in games.values())
    assets = kit/"assets"

    if cache is None:
        receipt = read(MEMORY/"offline.json")
        url = f"https://github.com/lucronn/sdcp/releases/download/{receipt['release']}/{receipt['asset']}"
        with urlopen(url,timeout=60) as response:
            archive = response.read()
        assert sha256(archive).hexdigest() == receipt["sha256"]
        cache = root/"offline"
        with tarfile.open(fileobj=BytesIO(archive)) as source:
            source.extractall(cache,filter="data")
    memory = run_path(str(MEMORY/"stage.py"))
    memory["stage"]("hard",sdk,root/"memory",cache,viewport=[1512,982])
    config = read(root/"memory/games.json")
    for child in (root/"memory/assets").iterdir():
        shutil.move(child,assets/child.name)
    for mode in ("easy","hard"):
        games["memory_"+mode] = dict(config["games"]["memory"], viewport=config["default_viewport"],
                                    controls=memory["controls_for"](mode))

    run_path(str(COLUMNS/"stage.py"))["stage"](sdk,root/"connect","transfer")
    config = read(root/"connect/games.json")
    assert read(root/"connect/stage.json") == read(COLUMNS/"offline-stage.json")
    shutil.move(root/"connect/assets/columns",assets/"columns")
    games["columns"] = dict(config["games"]["columns"], viewport=config["default_viewport"])

    board = read(CRATES/"fixture-0.json")
    files = board["games"]["original"]["files"]
    with tarfile.open(CRATES/"board-0-source.tar.gz") as source:
        assert sorted(source.getnames())==sorted(files)
        source.extractall(assets/"warehouse",filter="data")
    for name,digest in files.items():
        assert sha256((assets/"warehouse"/name).read_bytes()).hexdigest()==digest
    games["warehouse"] = dict(title="Practice warehouse", genre="Puzzle", published=False,
                              description=board["description"],controls=board["controls"],
                              viewport=board["viewport"],entry="warehouse/index.html")
    assert set(k for k,v in games.items() if not v["published"])==ANONYMOUS
    (kit/"games.json").write_text(json.dumps(registry,indent=2)+"\n")
    return kit


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("sdk",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--cache",type=Path)
    args=cli.parse_args()
    stage(args.sdk.resolve(),args.output.resolve(),args.cache)
