"""Compare the frozen player on the first full cameras from the selected notebook."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
MAZE = HERE.parent
REPLAY = MAZE.parent / "moving-lanes/transfer/multiple-frogs/replay.py"


def read(path):
    return json.loads(path.read_bytes())


def originals():
    three = read(MAZE / "opening-bounds/three-native-games.json")["games"]
    records = {name: (key, three[name]["game"]) for name, key in
               (("December", "a"), ("February", "b"), ("April", "c"))}
    records["May"] = "k", read(MAZE / "opening-bounds/may-opening-clocks.json")["games"]["revised"]
    records["July"] = "m", read(MAZE / "repeated-corridor/selected-july-clock.json")["games"]["released"]
    return records


def check(source, kit, archives, output):
    pins = read(HERE / "builds.json")
    with TemporaryDirectory() as tmp:
        rebuilt = Path(tmp) / "trial.ipynb"
        subprocess.run([sys.executable, "build_submission.py", rebuilt], cwd=source, check=True)
        with rebuilt.open("rb") as file:
            if file_digest(file, "sha256").hexdigest() != pins["trial"]["notebook"]:
                raise ValueError("Trial source differs from its frozen notebook")
    results = {}
    for name, (key, record) in originals().items():
        archive = archives / record["archive"]
        with archive.open("rb") as file:
            if file_digest(file, "sha256").hexdigest() != record["sha256"]:
                raise ValueError(f"Wrong original camera for {name}")
        with TemporaryDirectory() as tmp:
            subprocess.run(["tar", "-xf", archive, "-C", tmp, f"cameras/{key}"], check=True)
            game = Path(tmp) / "cameras" / key
            if read(game / "practice.json")["notebook_sha256"] != pins["release"]["notebook"]:
                raise ValueError("Baseline camera belongs to a different notebook")
            result = json.loads(subprocess.check_output([sys.executable, REPLAY, source, kit, game]))
        results[name] = {"archive": archive.name, "sha256": record["sha256"], "replay": result}
        print(name, result["turns"], result["first_difference"], flush=True)
    output.write_text(json.dumps({"notebooks": pins, "games": results}, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "archives", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    a = cli.parse_args()
    check(a.source, a.kit, a.archives, a.output)
