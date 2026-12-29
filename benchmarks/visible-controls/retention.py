"""Compare a notebook's replies with all three archived issue 385 puzzle runs."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns


ARCHIVE = "number-instructions/cameras.tar.xz"
REFERENCE = "number-instructions/local-replay.json"
CELLS = "submission-output/compact-policy-sources/notebook_imports.py"
CAMERA = "unfamiliar-paddle/camera_replay.py"
RECEIPTS = "notebook-receipts/replay.py"
HELPERS = "disc-captures/proof.py"
PINS = {
    ARCHIVE: "6ebedf19e4b606b69c6dffacc7020f3ca5a445a1a7de732f5e9930c09e1e5ede",
    REFERENCE: "08e8fb2d49cbad10d9d371bab75909d386056557c6e79511b083771a5b912f85",
    CELLS: "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    CAMERA: "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
    RECEIPTS: "68f60c7ce9a437c2d1e52ed19d855fcaa0f18a4bdfe6fa375ebaa9a4212d127b",
    HELPERS: "091df0a640430ff56885922a2030b606102ba4e2c74e6b7974c0411b382b7e25",
}
SDK = {
    "gga/protocol.py": "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6",
    "kaggle_evaluation/core/relay.py": "e86bc7173bb89abc74b927a4c1f81ecc0e13ad2768569ac6ef67eeeafca30358",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_game(folder, expected, camera, replay):
    for name, pin in expected["evidence"].items():
        assert digest(folder / name) == pin, folder / name
    requests = sha256()
    elapsed = []

    def timed_camera(*args):
        # Exclude JPEG loading and wire reconstruction. Include SDK validation.
        for packet in camera(*args):
            requests.update(bytes.fromhex(packet[1]["wire_sha256"]))
            start = perf_counter_ns()
            yield packet
            elapsed.append((perf_counter_ns() - start) / 1e6)

    result = replay(folder, timed_camera, Path.cwd())
    assert requests.hexdigest() == expected["ordered_requests"]
    assert result["seed"] == expected["seed"]
    assert len(elapsed) == result["verified_requests"] == expected["calls"]
    result["ordered_requests"] = requests.hexdigest()
    result["replay_and_validation_ms"] = dict(
        mean=round(sum(elapsed) / len(elapsed), 3), maximum=round(max(elapsed), 3),
        slowest_frame=4 * (elapsed.index(max(elapsed)) + 1),
        over_200ms=sum(ms >= 200 for ms in elapsed),
    )
    return result


def check(benchmarks, kit, book):
    for root, pins in ((benchmarks, PINS), (kit, SDK)):
        for path, pin in pins.items():
            assert digest(root / path) == pin, root / path
    reference = json.loads((benchmarks / REFERENCE).read_bytes())
    receipts = run_path(str(benchmarks / RECEIPTS))
    camera = run_path(str(benchmarks / CAMERA))["camera_turns"]
    stage = Path.cwd()
    modules = receipts["restore"](book, benchmarks / CELLS, stage)
    sys.path[:0] = [str(stage), str(kit)]
    code = ["".join(c["source"]) for c in json.loads(book.read_bytes())["cells"] if c["cell_type"] == "code"]
    native = run_path(str(benchmarks / HELPERS))["compile_helpers"](code[-2])
    assert set(native) == set(reference["native"])
    folders = {name: Path("pairs", f"{name}-trial") for name in reference["games"]}
    with tarfile.open(benchmarks / ARCHIVE) as archive:
        prefixes = {folder.parts for folder in folders.values()}
        members = (entry for entry in archive if Path(entry.name).parts[:2] in prefixes)
        archive.extractall(members=members, filter="data")
    games = {}
    for name, folder in folders.items():
        game = check_game(folder, reference["games"][name], camera, receipts["replay"])
        assert game["recorded_notebook"] == reference["notebook"]
        games[name] = game
    loaded = receipts["loaded_files"](stage, modules, kit)
    totals = {key: sum(game[key] for game in games.values())
              for key in ("verified_requests", "camera_samples", "verified_receipts", "callbacks", "matching_actions")}
    assert (totals["verified_requests"], totals["camera_samples"], totals["verified_receipts"]) == (447, 1788, 444)
    return dict(notebook=digest(book), reference=reference["notebook"], benchmarks=PINS,
                sdk=SDK, native=native, loaded=loaded, games=games, **totals,
                mismatches=sum(len(game["differences"]) for game in games.values()),
                passed=all(game["passed"] for game in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "kit", "book", "output"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        report = check(args.benchmarks, args.kit, args.book)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["matching_actions"], "matches,", report["mismatches"], "differences")
    if not report["passed"]:
        raise SystemExit(1)
