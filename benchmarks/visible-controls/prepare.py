"""Rebuild the comparison tools from the pinned independent-circuit study."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PARENT = "20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72"
TOOLS = {
    "circuit.py": "26661757cef3557b02b9ec9cde2facb69792981b342579d51db66a1243fe4fa7",
    "grade.py": "7296311486a2f03a5bea8e78299b91d68b785623fedced53902e5c9c72fa8bfa",
    "replay.py": "ebcb5693480764c4ba8c0b7b8e039c8c70f2f5ca75f81956ee5f1640a1f5bc69",
    "film.py": "7a2af3aa9596811f46cd239a5aa7dd797c9dd49f63ac07643cde613b8f34f787",
    "archive.py": "81c852bd4e42055f27614101bc92168674b25672828c63a3365d8b0eca9d0a78",
    "test_circuit.py": "a05a0fd7b8c3bdce0d58bf41cd0d4a0136d844025415220930495f21f28b72e8",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def install(base, report, cohort, out):
    build = json.loads(report.read_bytes())
    assert build["parent"] == PARENT
    series = dict(set=cohort, build=digest(report), notebook=build["notebook"])
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    with TemporaryDirectory(dir=out.parent) as directory:
        tools = Path(directory) / "tools"
        tools.mkdir()
        for name, pin in TOOLS.items():
            assert digest(base / name) == pin
            copyfile(base / name, tools / name)
        run(["git", "apply", "--whitespace=error", str(HERE / "evaluation.patch")], cwd=tools, check=True)
        (tools / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        games = base / "games" if cohort == "known" else HERE / "games"
        copytree(games, tools / "games")
        program = run_path(str(tools / "circuit.py"))
        for name in program["GAMES"]:
            program["case_for"](name)
        tools.rename(out)


def restore_parent(base, out):
    """Reuse the original #385 decisions and opening checks only for known games."""
    assert digest(base / "results.json") == "590eb7d6d08689311a13dc3c7b7298e1c5056f2081f2757badf3ec613ecf6c85"
    assert digest(base / "controls.json") == "e148c76bed750392fcc3c5b75a62a9dc3f1baf1ae110a6df25f4765df846918c"
    program = run_path(str(out / "circuit.py"))
    assert program["GAMES"] == program["KNOWN"]
    read = program["read"]
    results = read(base / "results.json")
    proofs = read(base / "controls.json")
    with TemporaryDirectory(dir=out) as directory:
        root = Path(directory)
        run([sys.executable, "-I", "-B", base / "archive.py", "unpack", base / "cameras", root], check=True)
        pairs = root / "selected"
        pairs.mkdir()
        for name in program["GAMES"]:
            case = program["case_for"](name)
            assert dict(proofs["cases"][name], order=case["order"]) == case
            for old, new in (("proof", "proof"), ("practice", "parent")):
                card = (proofs["observations"][name] if old == "proof"
                        else results["games"][name]["players"]["practice"])
                source = root / "pairs" / f"{name}-{old}"
                assert all(digest(source / key) == pin for key, pin in card["evidence"].items())
                source.rename(pairs / f"{name}-{new}")
        pairs.rename(out / "pairs")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cohort", choices=["known", "fresh"])
    for key in ("benchmarks", "build", "out"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("--with-parent", action="store_true")
    args = cli.parse_args()
    if not __debug__ or (args.with_parent and args.cohort != "known"):
        cli.error("Only reuse prior footage for the known set, with assertions enabled.")
    source = args.benchmarks / "independent-circuit"
    install(source, args.build, args.cohort, args.out)
    if args.with_parent:
        restore_parent(source, args.out)
