"""Reconstruct the revision 33 source installation and regression inputs for qualify.py."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
import tarfile
from tempfile import TemporaryDirectory


PARENT = "c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546"
BUILDER = "b953d5ca8a5b9a1960d70deb6e3bfadc11a9913d868a059ea95d94ab63d29304"
CAMERAS = {
    ("fresh", "volley"): "41d8a94688a813b71551c3c0a5485f01cf6dc37a4e532546c6d6955cbb979651",
    ("fresh", "strike"): "8760dbee8196f66737df1632b127e10ee8ab6d5a4472fd7f95c42e5b6f621765",
    ("known", "aim"): "f80605b39abb261ae096c38abee630f89aa02baf9031914e909f96135a2b990e",
    ("known", "rally"): "d4af2eb0f3c9adb3fc3b6fce5115f169ce558d4e5a3d2e03864330010880646c",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def builder(root, benchmarks):
    """Restore the ordinary source builder with the same packed cells and compiled search as revision 33."""
    path = root / "build_submission.py"
    assert digest(path) == "676ee0782cef0f8c85cba41cd5e43cd1f48d99625b53f8729fff780d0772ecf5"
    run(["git", "apply", "--whitespace=error", benchmarks / "notebook-headroom/builder.patch"],
        cwd=root, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(root.parent)), check=True)
    source = path.read_text()
    packed = ("agent", "column-game", "button-print", "change-scan", "line-board", "ring-stack",
              "disc-board", "targeting", "group-puzzle", "tile-toggle")
    modules = ("movement", "targeting", "directed", "action_receipt", "disc_board")
    cells = [f"            code_cell('{name.replace('_', '-')}', '%%writefile {name}.py\\n' + "
             f"Path(__file__).with_name('{name}.py').read_text(encoding='utf-8')),\n" for name in modules]
    insertions = {
        '    "crate-puzzle",': "".join(f'    "{id_}",\n' for id_ in packed),
        "    prepare = ": "    disc = base64.b64encode(zlib.compress((folder / 'disc_search.c').read_bytes(), 9)).decode('ascii')\n",
        '            + "results = build_native_helpers':
            '''            + f"native_sources['disc_search_v1.so'] = zlib.decompress(base64.b64decode({disc!r})).decode()\\n"\n''',
        "            code_cell('native-helpers',": "".join(cells),
    }
    for anchor, addition in insertions.items():
        assert source.count(anchor) == 1
        source = source.replace(anchor, addition + anchor)
    path.write_text(source)
    assert digest(path) == BUILDER


def cameras(benchmarks, output):
    for (group, game), pin in CAMERAS.items():
        archive = benchmarks / "visible-controls" / group / "cameras" / (game + ".tar.xz")
        assert digest(archive) == pin
        roles = "(?:trial|proof)" if group == "fresh" else "trial"
        member = re.compile(rf"pairs/{game}-{roles}/(?:pictures\.json|camera-requests\.jsonl|turns\.jsonl|pictures/[a-f0-9]{{64}}\.jpg)")
        with tarfile.open(archive, "r|xz") as stream:
            for item in stream:
                if member.fullmatch(item.name):
                    assert item.isfile()
                    path = output / group / item.name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as handle:
                        handle.write(stream.extractfile(item).read())


def prepare(args):
    assert digest(args.parent) == PARENT
    book = json.loads(args.parent.read_bytes())
    parent = args.benchmarks / "round-entry/restart-phrases/build.json"
    assert digest(parent) == "86bed35fef13135422abbdd73b7bf8fe856baf64cb916835139eb490a11b0a71"
    manifest = json.loads(parent.read_bytes())
    sys.path.insert(0, str(args.source))
    from notebook_imports import python_cells

    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / "support"
        installed = stage / "installed"
        copytree(args.source, installed, ignore=ignore_patterns("__pycache__", "*.pyc", "*.so"))
        for name, body in python_cells(book):
            assert sha256(body).hexdigest() == manifest["files"][name]
            (installed / name).write_bytes(body)
        assert all(digest(installed / k) == v for k, v in manifest["files"].items())
        copyfile(args.benchmarks / "disc-endings/disc_search.c", installed / "disc_search.c")
        builder(installed, args.benchmarks)
        notebook = stage / "parent.ipynb"
        run([sys.executable, "-B", "build_submission.py", notebook], cwd=installed, check=True)
        assert digest(notebook) == PARENT
        cell, = (c for c in book["cells"] if c["id"] == "native-helpers")
        run([sys.executable, "-I", "-B", "-"], cwd=installed, input="".join(cell["source"]), text=True, check=True)
        assert len(list(installed.glob("*.so"))) == 8
        cameras(args.benchmarks, stage / "archive")
        stage.rename(args.output)
    print("Verified parent notebook, source builder, eight compiled helpers and four regression archives")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(cli.parse_args())
